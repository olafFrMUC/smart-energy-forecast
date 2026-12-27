# smart-energy-forecast

[![CI](https://github.com/olafFrMUC/smart-energy-forecast/actions/workflows/ci.yml/badge.svg)](https://github.com/olafFrMUC/smart-energy-forecast/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

168-hour (15-minute resolution, 672 intervals) German electricity price, renewable generation, load, and derived CO2-mix-proxy forecast application, built as an **[AI-Workshop](https://github.com/olafFrMUC/olafs-ai-sw-workshop) engineering showcase**.

## Live Demo

- **URL:** `https://sef-demo.geo-knowledge.de` *(password-protected demo instance — credentials available on request)*

![Smart Energy Forecast weekly view](docs/screenshot.png)

## Overview

`smart-energy-forecast` demonstrates a traceable, test-driven V-model engineering workflow from requirements through implementation, independent review, and live operation:

- **168-hour / 15-minute forecasts** for German (`DE-LU`) day-ahead/estimated electricity prices (plus configurable retail tariff components), solar/wind/biomass/run-of-river generation, grid load, residual load, and derived CO2 intensity.
- **Self-learning & guarded recalibration** with chronological holdout validation, composite target guards, and a deterministic SQLite run/lease ledger.
- **Bilingual (`EN` / `DE`) web UI** with interactive ECharts visualizations, exact-interval inspection, charging-window recommendations, built-in help, and a read-only prospective archive & live-accuracy view.
- **Fixture and live modes** (`SEF_DATA_MODE=fixture` for deterministic offline execution; `SEF_DATA_MODE=live` for public Open-Meteo and Energy-Charts feeds, with automatic SMARD.de fallback).

## Architecture & Stack

- **Backend:** Python 3.11+, FastAPI, SQLite persistence (`src/backend/`)
- **Frontend:** React, Vite, TypeScript, ECharts with full `EN` / `DE` language toggle (`src/frontend/`)
- **Packaging:** Docker & Docker Compose (`src/docker-compose.yml`)
- **Engineering & Traceability Registers:** V-model artifacts (`01-requirements/` .. `08-system-validation/`), `STATE.md`, `BACKLOG.md`, `BEHAVIOUR.md`, `DECISIONS.md`, `CHANGELOG.md`, and graph tooling (`tools/`)

<!-- arch-diagram:start -->
```mermaid
flowchart TB
    subgraph EXT["External Data Sources"]
        OM["Open-Meteo weather API"]
        EC["Energy-Charts market & grid API"]
        SMARD["SMARD.de fallback API (Bundesnetzagentur)"]
        CO2["Derived CO2 proxy / fixture mode"]
    end

    subgraph BE["Backend (src/backend/)"]
        SUB001["SUB-001: Source ingestion"]
        SUB002[("SUB-002: Time-series persistence (SQLite)")]
        SUB003["SUB-003: Weekly forecast generation"]
        SUB004["SUB-004: Forecast learning & activation"]
        SUB005["SUB-005: Forecast application service (FastAPI)"]
    end

    subgraph UI["Clients & UI (src/frontend/)"]
        SUB006["SUB-006: Forecast web UI (React / ECharts)"]
        EXTCLI["External API clients (X-API-Key)"]
    end

    subgraph PKG["Packaging & Runtime"]
        SUB007["SUB-007: Portable product packaging (Docker Compose, x86_64 / ARM64)"]
        PROFILES["Runtime profiles: local | cloud"]
    end

    OM -->|"IF-001"| SUB001
    EC -->|"IF-002"| SUB001
    SMARD -.->|"IF-002 fallback"| SUB001
    CO2 -->|"IF-003"| SUB001

    SUB001 <-->|"IF-004"| SUB002
    SUB002 <-->|"IF-004"| SUB003
    SUB002 <-->|"IF-004"| SUB004

    SUB003 <-->|"IF-005"| SUB004
    SUB005 <-->|"IF-005"| SUB003

    SUB005 -->|"IF-006: /api/v1/forecast"| SUB006
    SUB005 -->|"IF-007: /api/v1/external/forecast"| EXTCLI

    SUB007 -->|"IF-008"| PROFILES
    PROFILES -.-> BE
    PROFILES -.-> UI
```
<!-- arch-diagram:end -->

> *Diagram note: CI (`tools/test_build_index.py`) verifies that all `SUB-###` and `IF-###` IDs in the diagram above match `04-architecture/architecture.md` exactly.*

## Quickstart

### 1. Docker Compose (recommended)

```sh
cd src
cp .env.example .env
# Edit .env and set SEF_API_KEYS (e.g. owner:<long-random-secret>)
# Keep SEF_DATA_MODE=fixture for offline demo mode, or set SEF_DATA_MODE=live
docker compose up --build -d
```

- Frontend UI: `http://localhost:3000`
- Backend health & API docs: `http://localhost:8000/health` and `http://localhost:8000/docs`

> Note: Never commit `src/.env` or real API keys. `src/.env.example` provides the template of supported environment variables.

### 2. Local Development & Tests

**Backend (Python 3.11+):**

```sh
cd src/backend
python -m pip install -e '.[test]'
pytest
SEF_DATA_MODE=fixture uvicorn app.service:app --port 8000
```

For optional live provider data (requires internet access):

```sh
SEF_DATA_MODE=live uvicorn app.service:app --port 8000
```

**Frontend (Node 20+):**

```sh
cd src/frontend
npm ci
npm test -- --run
npm run build
```

**Register & Graph Tooling (from repository root):**

```sh
python tools/build_index.py
python -m pytest tools/
```

## Data Sources, Attribution & Limitations

When running in `SEF_DATA_MODE=live`, public data is retrieved from:

- **Weather data:** [Open-Meteo](https://open-meteo.com/) — licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Electricity market & generation data:** [Energy-Charts](https://energy-charts.info/) (Fraunhofer ISE) — licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with automatic fallback to [SMARD.de](https://www.smard.de/) (Bundesnetzagentur, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) when Energy-Charts is unavailable.

### Honesty & Scope Notice

- **Derived CO2 proxy:** CO2 intensity is internally derived from the active market generation mix (Energy-Charts, or SMARD.de fallback) and IPCC emission factors. It is a **carrier-mix proxy**, not measured real-time grid carbon intensity.
- **Experimental forecasts:** All forecasts are experimental and provided for engineering demonstration without accuracy guarantees or warranty.
- **R2 EV/charging scope:** Vehicle integration and automated charging control remain concept-only in the V-model registers and are not part of the R1 runtime.

## Repository Structure

| Folder / File | Purpose |
|---|---|
| `src/` | Application source code (`backend/`, `frontend/`, `fixtures/`, `docker-compose.yml`) |
| `scripts/` | Offline evaluation and prospective capture tooling |
| `docs/` | User manual (`BENUTZERHANDBUCH.md`) |
| `01-requirements/` .. `08-system-validation/` | V-model engineering phases |
| `tools/` | Register indexer, traceability graph builder, and validation tests |
| `STATE.md`, `BACKLOG.md`, `CHANGELOG.md`, `DECISIONS.md` | Project control registers |

## License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.
