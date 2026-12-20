from dataclasses import dataclass
from datetime import timedelta

from .domain import utc


@dataclass(frozen=True)
class Metric:
    target: str
    horizon_hours: int
    name: str
    value: float


def evaluate(observations: list[dict], model_version: str = "candidate") -> list[Metric]:
    metrics = []
    for target in ("price", "grid_demand", "co2"):
        for horizon in (24, 48, 72, 168):
            rows = [row for row in observations if row["target"] == target and row["horizon_hours"] == horizon]
            errors = [float(row["forecast"]) - float(row["observed"]) for row in rows]
            if not errors:
                raise ValueError(f"No observations for {target}/{horizon}")
            metrics.append(Metric(target, horizon, "mae", sum(abs(e) for e in errors) / len(errors)))
            metrics.append(Metric(target, horizon, "rmse", (sum(e * e for e in errors) / len(errors)) ** 0.5))
    return metrics


def sample_weights(observations: list[dict], now) -> dict[str, float]:
    weights = {"recent_90d_min": float("inf"), "older_max": 0.0}
    for row in observations:
        weight = 2.0 if utc(now) - utc(row["ts"]) <= timedelta(days=90) else 1.0
        if weight > 1:
            weights["recent_90d_min"] = min(weights["recent_90d_min"], weight)
        else:
            weights["older_max"] = max(weights["older_max"], weight)
    return weights


def activate(repository, candidate: str, validation: dict, policy: dict) -> str:
    controls = {name: validation[name] for name in policy}
    passed = all(controls[name] <= policy[name] for name in controls)
    previous = repository.get_active_model()
    retained = previous["version"] if previous else "initial-model"
    version = candidate if passed else retained
    repository.set_active_model(version, {"candidate": candidate, "controls": controls, "policy": policy, "replaced": passed})
    return version
