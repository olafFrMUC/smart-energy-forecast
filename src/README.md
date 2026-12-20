# Smart Energy Forecast MVP

Seven MVP boundaries provide fixture/live weather and market ingestion, SQLite, 672-interval forecasting, learning, FastAPI, React/ECharts and common packaging. `SEF_DATA_MODE=fixture` is the deterministic default. `SEF_DATA_MODE=live` uses actual Open-Meteo weather and Energy-Charts market data; CO2 remains explicitly internal derived/estimated development data until Electricity Maps token and rights exist.

## Local operation

```sh
cd backend
python -m pip install -e '.[test]'
pytest
SEF_DATA_MODE=fixture uvicorn app.service:app --port 8000
# Live weather/market (public providers; internet required):
SEF_DATA_MODE=live uvicorn app.service:app --port 8000
```

Live startup performs bounded current/forecast requests. On-demand refresh caches weather for four hours, refreshes market/carbon hourly, and requests next-day prices at/after 13:15 Europe/Berlin. Later failures preserve the last good bundle as `stale_last_good`; initial failure is unavailable. `/health` and the UI show actual mode and source limitations.

### Durable recalibration and optional schedule

Renewable, load/price and CO2 recalibration use one persistent SQLite run ledger per scheduled day. The run key binds that day to an immutable input-snapshot hash; candidate/active/outcome writes are atomic per family and protected by an expiring database lease with fencing. Successful restarts are idempotent, only incomplete families retry, and stale/insufficient or unchanged input retains the previous active models. `/health` exposes the safe `recalibration` evidence, including scheduler state, run/family outcomes, attempts, input cutoff/hash prefix and active versions.

The in-app scheduler is **disabled by default**. Production enabling is a separate Owner operations decision. To deliberately enable the proposed 01:00 Europe/Berlin run, set this in the local deployment environment and recreate the backend:

```dotenv
SEF_CALIBRATION_SCHEDULE_ENABLED=true
SEF_CALIBRATION_SCHEDULE_TIME=01:00
SEF_CALIBRATION_SCHEDULE_TIMEZONE=Europe/Berlin
```

When enabled, only the lifespan-managed worker refreshes and activates; forecast/health requests do not independently recalibrate. Startup and each poll consider only the latest due run. Days missed since the previous durable scheduler marker are recorded as `missed`/incomplete; there is no bulk history request or automatic backfill. Repeated refresh failures use bounded exponential backoff. Optional `SEF_CALIBRATION_MAX_INPUT_AGE_HOURS` (default 36) and `SEF_CALIBRATION_LEASE_SECONDS` (default 300) bound evidence freshness and writer ownership. Disable the scheduler to return to the hardened on-demand path.

```sh
cd frontend
npm ci
npm test -- --run
npm run build
```

## Raspberry Pi operation

**Verified on Raspberry Pi 5 Model B Rev 1.1 (4 CPU/8 GB), Debian 12 ARM64, official Docker 29.9.2 and Compose 5.7.0 at clean commit/remote `92ca459` (CHG-015).** Both linux/arm64 images built; backend healthy/frontend up, LAN live health/UI/API journeys passed, and fixture generation took 0.201597 s. Physical-browser and identical-digest x86_64/cloud validation remain open (BKL-003/BKL-005). Use a trusted LAN with internet access.

### Native Python (not Pi-verified)

Prerequisites: Python 3.11+; Node 20 only for frontend development/build.

```sh
cd src/backend
python3 -m venv .venv-sef
.venv-sef/bin/pip install -e '.[test]'
SEF_DATA_MODE=live .venv-sef/bin/uvicorn app.service:app --host 0.0.0.0 --port 8000
```

Use `SEF_DATA_MODE=fixture` for offline deterministic operation.

### Docker Compose (verified on Pi 5 ARM64)

The current Pi user is not in the docker group; use `sudo docker compose` as shown. Do not print the API secret.

1. Install Docker Engine and the Docker Compose plugin using Docker's current supported instructions for the Pi operating system. Verify `sudo docker version` and `sudo docker compose version`.
2. Clone the Owner's repository and enter the product directory:

   ```sh
   git clone https://github.com/your-github-user/smart-energy-forecast.git
   cd smart-energy-forecast/src
   ```

3. Create `src/.env` locally. Replace the placeholder with a long random Owner secret; never commit this file:

   ```dotenv
   SEF_DATA_MODE=live
   SEF_PROFILE=local
   SEF_API_KEYS=owner:<long-random-secret>
   SEF_EXTERNAL_ACCESS_ENABLED=false
   ```

4. Build/start and inspect:

   ```sh
   sudo docker compose up --build -d
   sudo docker compose ps
   sudo docker compose logs --tail=100 backend frontend
   curl --fail http://raspberrypi.local:8000/health
   ```

   Open `http://raspberrypi.local:3000` in a LAN browser. Health/UI must show `live_weather_market_derived_co2` and its source limitations; this is not live CO2.

5. Update from the repository and rebuild:

   ```sh
   cd smart-energy-forecast/src
   git pull --ff-only
   sudo docker compose up --build -d
   sudo docker compose ps
   ```

The named volume `sef-data` persists `/app/var/sef-runtime.db` across rebuilds and `docker compose down`; it contains model/raw learning data, not the API secret. Keep `.env` outside Docker images and do not print either file.

6. Stop without deleting images:

   ```sh
   sudo docker compose down
   ```

External API access is disabled by default. Only after deliberately setting `SEF_EXTERNAL_ACCESS_ENABLED=true` and recreating the backend, an authorized LAN client can use:

```sh
curl --fail -H 'X-API-Key: <long-random-secret>' http://raspberrypi.local:8000/api/v1/external/forecast
```

**LAN-only security:** do not expose ports 3000/8000 to the internet or untrusted networks. Restrict them to the trusted LAN/firewall, keep the API key secret, and enable external access only when required. No Electricity Maps call is made; no token is needed for derived CO2 mode. The actual Pi deployment used `sudo docker compose`; no secret output is part of this record.
