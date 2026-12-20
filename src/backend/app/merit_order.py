"""Configurable, deliberately simple residual merit-order dispatch assumptions."""

# Renewable output is already deducted in residual_load(); zero capacities here
# prevent dispatching it twice. Nuclear capacity defaults to zero for post-2023 DE.
DEFAULT_STACK = [
    {"carrier": "wind", "capacity_mw": 0.0, "marginal_eur_mwh": 0.0},
    {"carrier": "solar", "capacity_mw": 0.0, "marginal_eur_mwh": 0.0},
    {"carrier": "hydro", "capacity_mw": 0.0, "marginal_eur_mwh": 0.0},
    {"carrier": "biomass", "capacity_mw": 0.0, "marginal_eur_mwh": 0.0},
    {"carrier": "nuclear", "capacity_mw": 0.0, "marginal_eur_mwh": 10.0},
    {"carrier": "lignite", "capacity_mw": 18000.0, "marginal_eur_mwh": 25.0},
    {"carrier": "coal", "capacity_mw": 20000.0, "marginal_eur_mwh": 45.0},
    {"carrier": "gas", "capacity_mw": 30000.0, "marginal_eur_mwh": 90.0},
    {"carrier": "imports", "capacity_mw": 15000.0, "marginal_eur_mwh": 120.0},
]


def dispatch(residual_mw: float, units: list[dict], surplus_ct_kwh: float, scarcity_ct_kwh: float) -> dict:
    """Select a marginal unit without clamping surplus prices or claiming unit telemetry."""
    if residual_mw < 0:
        return {
            "marginal_unit": "surplus_export_curtailment",
            "merit_cost_ct_kwh": surplus_ct_kwh + residual_mw / 10000,
            "surplus_mw": -residual_mw,
            "import_export": "potential_export_or_curtailment",
        }
    remaining = residual_mw
    for unit in sorted(units, key=lambda item: item["marginal_eur_mwh"]):
        available = max(0.0, float(unit["capacity_mw"]))
        if remaining <= available:
            return {
                "marginal_unit": unit["carrier"],
                "merit_cost_ct_kwh": float(unit["marginal_eur_mwh"]) / 10,
                "surplus_mw": 0.0,
                "import_export": "imports" if unit["carrier"] == "imports" else "domestic_stack",
            }
        remaining -= available
    return {
        "marginal_unit": "scarcity_beyond_imports",
        "merit_cost_ct_kwh": scarcity_ct_kwh,
        "surplus_mw": 0.0,
        "import_export": "imports_exhausted_scarcity_assumption",
    }


def linear_regression(features: list[list[float]], targets: list[float]) -> list[float]:
    """Small ordinary-least-squares solver with a deterministic ridge fallback."""
    columns = len(features[0])
    matrix = [[sum(row[i] * row[j] for row in features) for j in range(columns)] + [sum(row[i] * target for row, target in zip(features, targets))] for i in range(columns)]
    for i in range(columns):
        matrix[i][i] += 1e-9
    for column in range(columns):
        pivot = max(range(column, columns), key=lambda row: abs(matrix[row][column]))
        matrix[column], matrix[pivot] = matrix[pivot], matrix[column]
        divisor = matrix[column][column]
        if abs(divisor) < 1e-12:
            raise ValueError("Singular merit-order calibration")
        matrix[column] = [value / divisor for value in matrix[column]]
        for row in range(columns):
            if row == column:
                continue
            factor = matrix[row][column]
            matrix[row] = [value - factor * pivot_value for value, pivot_value in zip(matrix[row], matrix[column])]
    return [matrix[i][-1] for i in range(columns)]


def fit_ridge_standardized(features: list[list[float]], targets: list[float], alpha: float) -> list[float]:
    """Fit L2-regularized linear regression on standardized non-intercept features, returning original-scale weights."""
    import math

    n = len(features)
    cols = len(features[0])
    means = [0.0] * cols
    stds = [1.0] * cols

    for j in range(1, cols):
        col_vals = [row[j] for row in features]
        m = sum(col_vals) / n
        var = sum((v - m) ** 2 for v in col_vals) / n
        s = math.sqrt(var)
        means[j] = m
        stds[j] = s if s > 1e-9 else 1.0

    xtx = [[0.0] * cols for _ in range(cols)]
    xty = [0.0] * cols
    for row, y in zip(features, targets):
        x_std = [1.0] + [(row[j] - means[j]) / stds[j] for j in range(1, cols)]
        for i in range(cols):
            xi = x_std[i]
            xty[i] += xi * y
            for j in range(i, cols):
                xtx[i][j] += xi * x_std[j]

    for i in range(cols):
        for j in range(i):
            xtx[i][j] = xtx[j][i]
        xtx[i][i] += 1e-9 if i == 0 else (alpha + 1e-9)

    matrix = [xtx[i] + [xty[i]] for i in range(cols)]
    for col in range(cols):
        pivot = max(range(col, cols), key=lambda r: abs(matrix[r][col]))
        matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
        divisor = matrix[col][col]
        if abs(divisor) < 1e-12:
            raise ValueError("Singular ridge system")
        matrix[col] = [v / divisor for v in matrix[col]]
        for r in range(cols):
            if r == col:
                continue
            factor = matrix[r][col]
            matrix[r] = [v - factor * pv for v, pv in zip(matrix[r], matrix[col])]

    w_std = [matrix[i][-1] for i in range(cols)]
    weights = [0.0] * cols
    weights[0] = w_std[0] - sum(w_std[j] * means[j] / stds[j] for j in range(1, cols))
    for j in range(1, cols):
        weights[j] = w_std[j] / stds[j]
    return weights
