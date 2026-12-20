import json
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone

from .domain import ContractError, utc


@dataclass(frozen=True)
class CalibrationLease:
    name: str
    owner_token: str
    fencing_generation: int
    expires_at: float


class SQLiteRepository:
    def __init__(self, path: str = ":memory:"):
        self.connection = sqlite3.connect(path, timeout=30, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self._connection_lock = threading.RLock()
        self._transaction_state = threading.local()
        self.migrate()

    @contextmanager
    def transaction(self, immediate: bool = False):
        """Serialize this connection and make legacy repository writes join an outer atomic unit."""
        with self._connection_lock:
            depth = getattr(self._transaction_state, "depth", 0)
            savepoint = f"sef_nested_{depth}"
            try:
                self.connection.execute("BEGIN IMMEDIATE" if immediate and depth == 0 else "BEGIN" if depth == 0 else f"SAVEPOINT {savepoint}")
                self._transaction_state.depth = depth + 1
                try:
                    yield
                except BaseException:
                    if depth == 0:
                        self.connection.rollback()
                    else:
                        self.connection.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
                        self.connection.execute(f"RELEASE SAVEPOINT {savepoint}")
                    raise
                else:
                    if depth == 0:
                        self.connection.commit()
                    else:
                        self.connection.execute(f"RELEASE SAVEPOINT {savepoint}")
            except sqlite3.Error as error:
                if depth == 0:
                    self.connection.rollback()
                raise ContractError("integrity_error", str(error)) from error
            finally:
                self._transaction_state.depth = depth

    def migrate(self):
        with self.transaction():
            self.connection.executescript("""
                CREATE TABLE IF NOT EXISTS observations (
                    series TEXT, location TEXT, ts TEXT, value REAL, unit TEXT,
                    origin TEXT, source_field TEXT, complete INTEGER,
                    PRIMARY KEY(series, location, ts));
                CREATE TABLE IF NOT EXISTS metrics (
                    target TEXT, horizon_hours INTEGER, name TEXT, value REAL,
                    model_version TEXT, PRIMARY KEY(target, horizon_hours, name, model_version));
                CREATE TABLE IF NOT EXISTS models (
                    id INTEGER PRIMARY KEY CHECK(id=1), version TEXT, evidence TEXT);
                CREATE TABLE IF NOT EXISTS forecasts (
                    issued_at TEXT PRIMARY KEY, payload TEXT);
                CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY, value TEXT);
                CREATE TABLE IF NOT EXISTS observation_runs (
                    run_id TEXT PRIMARY KEY, provider TEXT, started_at TEXT, quality_status TEXT);
                CREATE TABLE IF NOT EXISTS raw_observations (
                    provider TEXT, location TEXT, carrier TEXT, ts TEXT, value REAL,
                    unit TEXT, origin TEXT, run_id TEXT, quality_status TEXT,
                    PRIMARY KEY(provider, location, carrier, ts));
                CREATE TABLE IF NOT EXISTS candidate_models (
                    version TEXT PRIMARY KEY, evidence TEXT, created_at TEXT);
                CREATE VIEW IF NOT EXISTS renewable_analysis AS
                    SELECT provider, location, carrier, ts, value, unit, origin,
                           run_id, quality_status FROM raw_observations;
                CREATE TABLE IF NOT EXISTS recalibration_runs (
                    run_key TEXT PRIMARY KEY,
                    scheduled_day TEXT NOT NULL UNIQUE,
                    input_hash TEXT NOT NULL,
                    input_cutoff TEXT,
                    status TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    started_at TEXT,
                    last_attempt_at TEXT,
                    completed_at TEXT,
                    created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS recalibration_run_families (
                    run_key TEXT NOT NULL,
                    family TEXT NOT NULL,
                    status TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    safe_failure TEXT,
                    input_cutoff TEXT,
                    input_hash TEXT NOT NULL,
                    started_at TEXT,
                    completed_at TEXT,
                    candidate_version TEXT,
                    selected_active_version TEXT,
                    previous_active_version TEXT,
                    previous_active_evidence TEXT,
                    result_json TEXT,
                    PRIMARY KEY(run_key, family),
                    FOREIGN KEY(run_key) REFERENCES recalibration_runs(run_key));
                CREATE TABLE IF NOT EXISTS recalibration_leases (
                    lease_name TEXT PRIMARY KEY,
                    owner_token TEXT NOT NULL,
                    fencing_generation INTEGER NOT NULL,
                    expires_at REAL NOT NULL);
                CREATE INDEX IF NOT EXISTS recalibration_run_history
                    ON recalibration_runs(scheduled_day, status);
            """)

    def append_points(self, points, complete: bool = True):
        rows = list(points)
        if not complete:
            raise ContractError("integrity_error", "Incomplete batch was not committed")
        with self.transaction():
            self.connection.executemany("""
                INSERT INTO observations VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(series, location, ts) DO NOTHING
            """, [(p.series, p.carrier or "", utc(p.ts).isoformat(), p.value, p.unit, p.origin, p.source_field, 1) for p in rows])
        return len(rows)

    def load_range(self, series: str, start: datetime, end: datetime):
        rows = self.connection.execute("SELECT * FROM observations WHERE series=? AND ts>=? AND ts<? ORDER BY ts", (series, utc(start).isoformat(), utc(end).isoformat())).fetchall()
        return [dict(row) for row in rows]

    def save_metrics(self, metrics, model_version: str):
        with self.transaction():
            self.connection.executemany("INSERT OR REPLACE INTO metrics VALUES (?, ?, ?, ?, ?)", [(m.target, m.horizon_hours, m.name, m.value, model_version) for m in metrics])

    def get_active_model(self):
        row = self.connection.execute("SELECT version, evidence FROM models WHERE id=1").fetchone()
        return dict(row) if row else None

    def set_active_model(self, version: str, evidence: dict):
        with self.transaction():
            self.connection.execute("INSERT INTO models VALUES (1, ?, ?) ON CONFLICT(id) DO UPDATE SET version=excluded.version,evidence=excluded.evidence", (version, json.dumps(evidence)))

    def replace_forecast(self, issued_at, payload: dict):
        with self.transaction():
            self.connection.execute("INSERT OR REPLACE INTO forecasts VALUES (?, ?)", (utc(issued_at).isoformat(), json.dumps(payload)))

    def load_forecast(self, issued_at=None):
        row = self.connection.execute("SELECT payload FROM forecasts WHERE issued_at=?", (utc(issued_at).isoformat(),)).fetchone() if issued_at else self.connection.execute("SELECT payload FROM forecasts ORDER BY issued_at DESC LIMIT 1").fetchone()
        return json.loads(row[0]) if row else None

    def capture_weather(self, samples, run_id: str, quality_status: str = "validated"):
        rows = list(samples)
        with self.transaction():
            self.connection.execute("INSERT OR REPLACE INTO observation_runs VALUES (?, ?, ?, ?)", (run_id, "open-meteo", datetime.now().isoformat(), quality_status))
            self.connection.executemany("INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(provider, location, carrier, ts) DO NOTHING", [("open-meteo", row.location_id, "weather", utc(row.ts).isoformat(), row.wind_100m_ms, "m/s", row.origin, run_id, quality_status) for row in rows])
            self.connection.executemany("INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(provider, location, carrier, ts) DO NOTHING", [("open-meteo", row.location_id, "radiation", utc(row.ts).isoformat(), row.radiation_wm2, "W/m2", row.origin, run_id, quality_status) for row in rows])
            self.connection.executemany("INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(provider, location, carrier, ts) DO NOTHING", [("open-meteo", row.location_id, "temperature_2m", utc(row.ts).isoformat(), row.temperature_2m_c, "Celsius", row.origin, run_id, quality_status) for row in rows])
            self.connection.executemany("INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(provider, location, carrier, ts) DO NOTHING", [("open-meteo", row.location_id, "cloud_cover", utc(row.ts).isoformat(), row.cloud_cover_pct, "percent", row.origin, run_id, quality_status) for row in rows])
        return len(rows)

    def capture_market(self, points, run_id: str, quality_status: str = "validated"):
        rows = list(points)
        with self.transaction():
            self.connection.execute("INSERT OR REPLACE INTO observation_runs VALUES (?, ?, ?, ?)", (run_id, "energy-charts", datetime.now().isoformat(), quality_status))
            self.connection.executemany("INSERT INTO raw_observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(provider, location, carrier, ts) DO NOTHING", [("energy-charts", "DE", row.series, utc(row.ts).isoformat(), row.value, row.unit, row.origin, run_id, quality_status) for row in rows])
        return len(rows)

    def save_candidate_model(self, version: str, evidence: dict):
        with self.transaction():
            self.connection.execute("INSERT OR REPLACE INTO candidate_models VALUES (?, ?, ?)", (version, json.dumps(evidence), evidence.get("activated_at", "")))

    def get_config(self, key: str):
        row = self.connection.execute("SELECT value FROM config WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def set_config(self, key: str, value: str):
        with self.transaction():
            self.connection.execute("INSERT OR REPLACE INTO config VALUES (?, ?)", (key, value))

    def learning_examples(self):
        rows = self.connection.execute("SELECT carrier, ts, value FROM raw_observations WHERE provider='energy-charts' ORDER BY ts").fetchall()
        grouped = {}
        required = {"load", "day_ahead_price", "wind_onshore", "wind_offshore", "solar", "biomass", "hydro"}
        for row in rows:
            grouped.setdefault(row["ts"], {})[row["carrier"]] = row["value"]
        return [{"ts": ts, **values} for ts, values in grouped.items() if required <= set(values)]

    def calibration_examples(self):
        from .domain import WeatherSample
        raw = self.connection.execute("SELECT * FROM raw_observations ORDER BY ts").fetchall()
        weather = {}
        observed = {}
        for row in raw:
            if row["provider"] == "open-meteo":
                weather.setdefault((row["ts"], row["location"]), {})[row["carrier"]] = row["value"]
            elif row["provider"] == "energy-charts" and row["carrier"] in ("wind_onshore", "wind_offshore", "solar"):
                observed.setdefault(row["ts"], {})[row["carrier"]] = row["value"]
        weather_by_ts = {}
        for (weather_ts, location), values in weather.items():
            weather_by_ts.setdefault(weather_ts, []).append((location, values))
        examples = []
        for ts, targets in observed.items():
            samples = []
            for location, values in weather_by_ts.get(ts, []):
                if len(values) < 4:
                    continue
                samples.append(WeatherSample(location, utc(ts), values["radiation"], values["weather"], values["temperature_2m"], values["cloud_cover"], "source_copy"))
            if samples and all(target in targets for target in ("wind_onshore", "wind_offshore", "solar")):
                examples.append({"ts": ts, "weather": samples, **targets})
        return examples

    def export_analysis_csv(self) -> str:
        import csv
        import io
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(("provider", "location", "carrier", "ts", "value", "unit", "origin", "run_id", "quality_status"))
        writer.writerows(self.connection.execute("SELECT * FROM renewable_analysis ORDER BY ts, carrier").fetchall())
        return output.getvalue()

    @staticmethod
    def _iso(now: datetime) -> str:
        return utc(now).isoformat()

    def acquire_calibration_lease(self, scheduled_day: str, owner_token: str, now: datetime, ttl_seconds: float) -> CalibrationLease | None:
        name = f"recalibration:{scheduled_day}"
        timestamp = utc(now).timestamp()
        with self.transaction(immediate=True):
            row = self.connection.execute("SELECT * FROM recalibration_leases WHERE lease_name=?", (name,)).fetchone()
            if row is not None and row["owner_token"] and row["expires_at"] > timestamp:
                return None
            generation = (row["fencing_generation"] if row is not None else 0) + 1
            expires_at = timestamp + ttl_seconds
            self.connection.execute("""
                INSERT INTO recalibration_leases VALUES (?, ?, ?, ?)
                ON CONFLICT(lease_name) DO UPDATE SET
                    owner_token=excluded.owner_token,
                    fencing_generation=excluded.fencing_generation,
                    expires_at=excluded.expires_at
            """, (name, owner_token, generation, expires_at))
        return CalibrationLease(name, owner_token, generation, expires_at)

    def assert_calibration_lease(self, lease: CalibrationLease, now: datetime):
        row = self.connection.execute("SELECT * FROM recalibration_leases WHERE lease_name=?", (lease.name,)).fetchone()
        if row is None or row["owner_token"] != lease.owner_token or row["fencing_generation"] != lease.fencing_generation or row["expires_at"] <= utc(now).timestamp():
            raise ContractError("calibration_lease_lost", "Recalibration lease is expired or fenced")

    def heartbeat_calibration_lease(self, lease: CalibrationLease, now: datetime, ttl_seconds: float):
        with self.transaction(immediate=True):
            self.assert_calibration_lease(lease, now)
            cursor = self.connection.execute("UPDATE recalibration_leases SET expires_at=? WHERE lease_name=? AND owner_token=? AND fencing_generation=?", (utc(now).timestamp() + ttl_seconds, lease.name, lease.owner_token, lease.fencing_generation))
            if cursor.rowcount != 1:
                raise ContractError("calibration_lease_lost", "Recalibration lease is expired or fenced")

    def release_calibration_lease(self, lease: CalibrationLease):
        with self.transaction(immediate=True):
            self.connection.execute("UPDATE recalibration_leases SET owner_token='', expires_at=0 WHERE lease_name=? AND owner_token=? AND fencing_generation=?", (lease.name, lease.owner_token, lease.fencing_generation))

    def calibration_lease_health(self, scheduled_day: str, now: datetime):
        row = self.connection.execute("SELECT fencing_generation, expires_at FROM recalibration_leases WHERE lease_name=?", (f"recalibration:{scheduled_day}",)).fetchone()
        if row is None:
            return {"held": False, "fencing_generation": None, "expires_at": None}
        return {"held": row["expires_at"] > utc(now).timestamp(), "fencing_generation": row["fencing_generation"], "expires_at": datetime.fromtimestamp(row["expires_at"], timezone.utc).isoformat() if row["expires_at"] else None}

    def _recalibration_run_from_row(self, row):
        if row is None:
            return None
        run = dict(row)
        families = self.connection.execute("SELECT * FROM recalibration_run_families WHERE run_key=? ORDER BY family", (run["run_key"],)).fetchall()
        run["families"] = {}
        for family_row in families:
            family = dict(family_row)
            family["result"] = json.loads(family["result_json"]) if family["result_json"] else None
            run["families"][family["family"]] = family
        return run

    def get_recalibration_run(self, scheduled_day: str):
        with self._connection_lock:
            row = self.connection.execute("SELECT * FROM recalibration_runs WHERE scheduled_day=?", (scheduled_day,)).fetchone()
            return self._recalibration_run_from_row(row)

    def latest_recalibration_run(self):
        with self._connection_lock:
            row = self.connection.execute("SELECT * FROM recalibration_runs ORDER BY created_at DESC, scheduled_day DESC LIMIT 1").fetchone()
            return self._recalibration_run_from_row(row)

    def create_recalibration_run(self, run_key: str, scheduled_day: str, input_hash: str, input_cutoff: str | None, family_snapshots: dict, started_at: datetime, lease: CalibrationLease):
        started = self._iso(started_at)
        with self.transaction(immediate=True):
            self.assert_calibration_lease(lease, started_at)
            self.connection.execute("INSERT INTO recalibration_runs VALUES (?, ?, ?, ?, 'running', 'running', ?, ?, NULL, ?)", (run_key, scheduled_day, input_hash, input_cutoff, started, started, started))
            for family, snapshot in family_snapshots.items():
                self.connection.execute("""
                    INSERT INTO recalibration_run_families (
                        run_key, family, status, attempts, safe_failure, input_cutoff,
                        input_hash, started_at, completed_at, candidate_version,
                        selected_active_version, previous_active_version,
                        previous_active_evidence, result_json)
                    VALUES (?, ?, 'pending', 0, NULL, ?, ?, NULL, NULL, NULL, ?, ?, ?, NULL)
                """, (run_key, family, snapshot["input_cutoff"], snapshot["input_hash"], snapshot["previous_active_version"], snapshot["previous_active_version"], snapshot["previous_active_evidence"]))
        return self.get_recalibration_run(scheduled_day)

    def begin_recalibration_family_attempt(self, run_key: str, family: str, lease: CalibrationLease, now: datetime):
        timestamp = self._iso(now)
        with self.transaction(immediate=True):
            self.assert_calibration_lease(lease, now)
            row = self.connection.execute("SELECT status FROM recalibration_run_families WHERE run_key=? AND family=?", (run_key, family)).fetchone()
            if row is None:
                raise ContractError("integrity_error", "Recalibration family is missing")
            safe_failure = "crash_reconciled" if row["status"] == "running" else None
            self.connection.execute("""
                UPDATE recalibration_run_families SET
                    status='running', attempts=attempts+1, safe_failure=?,
                    started_at=COALESCE(started_at, ?), completed_at=NULL
                WHERE run_key=? AND family=?
            """, (safe_failure, timestamp, run_key, family))
            self.connection.execute("UPDATE recalibration_runs SET status='running', outcome='running', last_attempt_at=? WHERE run_key=?", (timestamp, run_key))

    def record_recalibration_family_result(self, run_key: str, family: str, result: dict, candidate_version: str | None, selected_version: str | None, lease: CalibrationLease, now: datetime):
        timestamp = self._iso(now)
        result_json = json.dumps(result, sort_keys=True, allow_nan=False)
        with self.transaction(immediate=True):
            self.assert_calibration_lease(lease, now)
            self.connection.execute("""
                UPDATE recalibration_run_families SET
                    status=?, safe_failure=NULL, completed_at=?, candidate_version=?,
                    selected_active_version=?, result_json=?
                WHERE run_key=? AND family=?
            """, (result["status"], timestamp, candidate_version, selected_version, result_json, run_key, family))
            self.connection.execute("UPDATE recalibration_runs SET last_attempt_at=? WHERE run_key=?", (timestamp, run_key))

    def record_recalibration_family_failure(self, run_key: str, family: str, safe_failure: str, lease: CalibrationLease, now: datetime):
        timestamp = self._iso(now)
        with self.transaction(immediate=True):
            self.assert_calibration_lease(lease, now)
            self.connection.execute("""
                UPDATE recalibration_run_families SET
                    status='failed', safe_failure=?, completed_at=?, result_json=NULL
                WHERE run_key=? AND family=?
            """, (safe_failure, timestamp, run_key, family))
            self.connection.execute("UPDATE recalibration_runs SET last_attempt_at=? WHERE run_key=?", (timestamp, run_key))

    def finalize_recalibration_run(self, run_key: str, lease: CalibrationLease, now: datetime):
        terminal = {"activated", "retained", "insufficient_data", "stale_input"}
        with self.transaction(immediate=True):
            self.assert_calibration_lease(lease, now)
            statuses = [row[0] for row in self.connection.execute("SELECT status FROM recalibration_run_families WHERE run_key=?", (run_key,)).fetchall()]
            if statuses and all(status in terminal for status in statuses):
                status = "completed"
                outcome = "degraded" if any(value in {"insufficient_data", "stale_input"} for value in statuses) else "succeeded"
                completed_at = self._iso(now)
            else:
                status = "incomplete"
                outcome = "partial" if any(value in terminal for value in statuses) else "failed"
                completed_at = None
            self.connection.execute("UPDATE recalibration_runs SET status=?, outcome=?, completed_at=? WHERE run_key=?", (status, outcome, completed_at, run_key))
            row = self.connection.execute("SELECT scheduled_day FROM recalibration_runs WHERE run_key=?", (run_key,)).fetchone()
        return self.get_recalibration_run(row[0])

    def latest_completed_family_cutoff(self, family: str, before_day: str):
        row = self.connection.execute("""
            SELECT f.input_cutoff FROM recalibration_run_families f
            JOIN recalibration_runs r ON r.run_key=f.run_key
            WHERE f.family=? AND r.scheduled_day<? AND r.status='completed'
              AND f.status IN ('activated', 'retained')
            ORDER BY r.scheduled_day DESC LIMIT 1
        """, (family, before_day)).fetchone()
        return row[0] if row else None

    def mark_missed_recalibration_day(self, scheduled_day: str, now: datetime):
        with self.transaction(immediate=True):
            cursor = self.connection.execute("INSERT OR IGNORE INTO recalibration_runs VALUES (?, ?, '', NULL, 'incomplete', 'missed', NULL, NULL, NULL, ?)", (f"{scheduled_day}:missed", scheduled_day, self._iso(now)))
            if cursor.rowcount:
                for family in ("renewable", "load_price", "co2"):
                    self.connection.execute("""
                        INSERT INTO recalibration_run_families (
                            run_key, family, status, attempts, safe_failure, input_cutoff,
                            input_hash, started_at, completed_at, candidate_version,
                            selected_active_version, previous_active_version,
                            previous_active_evidence, result_json)
                        VALUES (?, ?, 'incomplete', 0, 'missed_schedule', NULL, '', NULL, NULL, NULL, NULL, NULL, NULL, NULL)
                    """, (f"{scheduled_day}:missed", family))

    def recalibration_run_evidence(self):
        latest = self.latest_recalibration_run()
        with self._connection_lock:
            last_success_row = self.connection.execute("SELECT * FROM recalibration_runs WHERE status='completed' ORDER BY completed_at DESC, scheduled_day DESC LIMIT 1").fetchone()
            history = self.connection.execute("SELECT status FROM recalibration_runs ORDER BY created_at DESC, scheduled_day DESC").fetchall()
        consecutive_failures = 0
        for row in history:
            if row["status"] == "completed":
                break
            consecutive_failures += 1
        last_success = self._recalibration_run_from_row(last_success_row)
        return {"latest": latest, "last_success": last_success, "consecutive_failures": consecutive_failures}

    def close(self):
        with self._connection_lock:
            self.connection.close()
