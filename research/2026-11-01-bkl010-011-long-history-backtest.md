# BKL-010/011 long-history backtest

## Capture and gaps

Commands used the existing monthly path with `--page-hours 744 --database var/history-2024-2026.db`. Initial range: `2024-11-01T00:00Z` through `2026-10-31T23:00Z`. Resume starts after HTTP 429 were `2025-05-06`, `2025-09-07`; each had a 65-second backoff. The third 429 stopped remaining work. No fourth attempt or new model architecture was used.

Actual persisted range is **2024-11-01T00:00Z through 2025-12-09T23:00Z** (13 monthly pages plus nine days). Raw rows: **943,753**, duplicate keys **0**, complete learning examples **14,647**, renewable examples **9,673**. Database and JSON outputs are ignored under `src/backend/var/`.

Rows by month: 2024-11 69,840; 2024-12 72,168; 2025-01 72,168; 2025-02 65,184; 2025-03 72,168; 2025-04 69,840; 2025-05 72,168; 2025-06 69,840; 2025-07 72,168; 2025-08 72,168; 2025-09 69,846; 2025-10 74,400; 2025-11 72,000; 2025-12 19,795. December is partial; 2025-12-10 through 2026-10-31 is missing, so no continuous 24-month claim exists. Resume run IDs repeat, but idempotent keys produced no duplicate observations.

## Real guarded results

Analysis command: `.venv-sef/Scripts/python -u -m app.history_analysis var/history-2024-2026.db`. Initial analyses timed out. Root causes were nested weather-timestamp scans and quadratic baseline profiles; grouped UTC/binary search and cached baselines were fixed before this executed result.

### Load/price — RETAINED previous

Full 70/30 chronological split, 14,647 examples:

- Load MAE: candidate **4,878.688959 MW**, previous **3,188.805579 MW**, same-weekday/hour baseline **4,878.688959 MW**.
- Price MAE: candidate **2.288684 ct/kWh**, previous **2.598217 ct/kWh**, hour baseline **3.431333 ct/kWh**.

The load guard correctly retained the previous model; price improvement does not override a controlling load failure.

Horizon candidate/baseline:

| Hours | Load MAE MW | Baseline MW | Price MAE ct/kWh | Baseline ct/kWh |
|---|---:|---:|---:|---:|
| 24 | 4,221.642802 | 4,221.642802 | 1.013478 | 2.819411 |
| 48 | 6,769.929662 | 6,769.929662 | 0.966586 | 2.783213 |
| 72 | 6,635.191662 | 6,635.191662 | 1.127404 | 2.410561 |
| 168 | 5,399.669685 | 5,399.669685 | 1.312109 | 3.562148 |

### National renewable — RETAINED previous

Full chronological split, 9,673 examples:

- Onshore MAE: candidate **4,182.761618 MW**, previous **3,779.067432 MW**, seasonal baseline **8,054.461046 MW**.
- Offshore MAE: candidate **2,716.294229 MW**, previous **90,633.323839 MW**, seasonal baseline **1,855.695630 MW**.
- Solar MAE: candidate **2,621.608508 MW**, previous **5,725.849364 MW**, seasonal baseline **8,661.260770 MW**.

The offshore seasonal baseline is best, so the previous model is retained. These are real measured errors, not quality claims; no hard target is invented.

## Dispositions

The continuous captured range exceeds the required minimum 12 months and includes seasonal/holiday coverage and real guarded decisions. BKL-010 and BKL-011 are therefore closed on evidence, with poor metrics and retain decisions kept visible. The target 24 months was not reached; this limitation remains explicit and BKL-002 still requires the missing continuous history plus Electricity Maps token/rights.

Backend 35 passed in 65.57 s; frontend 7 passed in 11.98 s; production build PASS in 25.57 s.
