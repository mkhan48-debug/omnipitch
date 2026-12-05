# OmniPitch

[![OmniPitch CI](https://github.com/mkhan48-debug/omnipitch/actions/workflows/ci.yml/badge.svg)](https://github.com/mkhan48-debug/omnipitch/actions/workflows/ci.yml)
[![OmniPitch Pages](https://github.com/mkhan48-debug/omnipitch/actions/workflows/pages.yml/badge.svg)](https://mkhan48-debug.github.io/omnipitch/)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=07101B)](https://react.dev/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-D22128.svg)](LICENSE)

**See the match. Trace the evidence. Improve the decision.**

OmniPitch is an evidence-first soccer decision-intelligence platform for analysts, coaches, academies, players, and researchers. It combines synchronized 2D tracking replay, geometric pass analysis, uncertainty-aware scientific baselines, coaching workflows, and reproducible reports in one traceable workspace.

Built by **Muhammad Rafae Khan** as a full-stack sports-analysis and applied-research platform.

> [!IMPORTANT]
> OmniPitch is a rigorous engineering and research baseline, not a claim of validated athlete cognition, calibrated match-outcome prediction, or production deployment. The included fixture is synthetic; experimental outputs are visibly labeled and abstain when required evidence is missing.

[![OmniPitch dark analysis workspace](apps/web/public/assets/omnipitch-stadium.png)](https://mkhan48-debug.github.io/omnipitch/)

## Start here

- **Explore it:** open the [interactive analyst preview](https://mkhan48-debug.github.io/omnipitch/). It uses a clearly labeled synthetic fixture and processes imported files locally.
- **Run it:** follow [Quick start](#quick-start) for the API, worker, database, and React workspace.
- **Review it:** read the [architecture](docs/architecture.md), [API guide](docs/api.md), and [data dictionary](docs/data_dictionary.md).
- **Audit it:** inspect the [model limitations](docs/model_limitations.md), [model cards](research/model_cards), and [security policy](SECURITY.md).
- **Contribute:** use the [contribution guide](CONTRIBUTING.md), [roadmap](ROADMAP.md), and issue templates.

## Why OmniPitch

Match data is only useful when a reviewer can tell what was measured, what was estimated, what was simulated, and what the system could not support. OmniPitch treats every analytical claim as an evidence problem:

1. Register authorized source material with checksums and provenance.
2. Normalize provider data without inventing missing coordinates.
3. Synchronize tracking, events, decisions, and coaching evidence.
4. Run deterministic baselines with explicit confidence and abstention.
5. Preserve versioned inputs, parameters, outputs, and audit events.
6. Export reproducible HTML/CSV reports rather than opaque scores.

## Evidence at a glance

| Capability | Current evidence | Boundary |
|---|---|---|
| Tracking replay | Bounded frame APIs, exact controls, player selection, and event navigation | Imported or synthetic frames only |
| Pass analysis | Deterministic lane geometry and relative feasibility | Not a calibrated completion probability |
| Reception detection | Causal heuristic with confidence and provenance | Provider events take priority |
| Orientation and visibility | Pose-aware contracts with coverage/error gates | Abstains when landmarks are insufficient |
| Belief and scan value | Causal toy baselines with explicit uncertainty | No claim about a player's internal cognition |
| Counterfactual simulation | Seeded 1–3 second conditional rollouts | Not an alternate-history fact |
| Coaching workflow | Evidence bookmarks, player assignments, and response-time attempts | Human review remains authoritative |
| Reports | Escaped HTML and structured CSV linked to evidence versions | No silent mutation of prior analysis |

## Architecture

```mermaid
flowchart LR
    A[Authorized match source] --> B[Import registration]
    B --> C[Durable worker]
    C --> D[(PostgreSQL)]
    C --> E[(Object storage)]
    D --> F[Versioned FastAPI]
    E --> F
    F --> G[React analyst workspace]
    G --> H[Replay and geometry]
    G --> I[Coaching assignments]
    G --> J[Evidence reports]
    K[(Redis)] --> C
    F --> K
```

The repository is a modular monolith: domain logic lives in replaceable Python packages, the API enforces tenant scope, a durable worker owns expensive jobs, and the React client consumes versioned contracts. See [docs/architecture.md](docs/architecture.md) for component and data-flow detail.

## What works

- Tenant-scoped workspaces and roles; cross-tenant resource identifiers disclose no data.
- Idempotent imports with internal object keys, source checksums, authorization confirmation, progress, retry/cancel state, and audit events.
- A streaming SkillCorner Open Data adapter with manifest, metadata, roster, event, tracking, and quality handling.
- Synchronized Canvas replay with exact frame controls, measured/interpolated state, player selection, and event navigation.
- Reception, pass-lane, orientation, visibility, belief-memory, scan-value, utility, and short-horizon simulation baselines.
- Evidence-linked decisions, bookmarks, player assignments, response-time attempts, HTML/CSV reports, and a purge lifecycle.
- Explicit `measured`, `estimated`, `simulated`, `experimental`, and `unavailable` states.
- Presets for all 20 Premier League clubs in the 2026/27 season plus FC Barcelona, Real Madrid, Paris Saint-Germain, Bayern München, Juventus, and Inter Milan. Presets contain names and workspace colors only—not official crests, match feeds, or branding.

## Quick start

Requirements: Python 3.12, Node.js 24, pnpm 11, and optionally Docker Compose.

```sh
cp .env.example .env
make setup
make migrate
make test
```

Run the API, worker, and web client in separate terminals:

```sh
make dev-api
make worker
make dev-web
```

Or start the local stack at `http://localhost:8080`:

```sh
docker compose up --build -d
docker compose ps
```

The API contract is available at `http://localhost:8000/docs`. The development seed is synthetic and is enabled only in development/test by default. Set `OMNIPITCH_SEED_SYNTHETIC_FIXTURE=false` for an empty workspace.

## Import an authorized open-data match

Review [ATTRIBUTION.md](ATTRIBUTION.md), choose a match identifier from the provider's current manifest, then run:

```sh
MATCH_ID=1996435 make download-sample
DESCRIPTOR=data/staging/skillcorner/1996435/bundle.json make import-match
```

The downloader streams provider assets, enforces size limits, records SHA-256 hashes, and creates a checksummed bundle descriptor. Registration never fetches an arbitrary user URL. The worker verifies every file again before the database transaction.

## Verification

```sh
.venv/bin/ruff check packages services scripts tests
.venv/bin/pytest -q
.venv/bin/python scripts/evaluate.py
cd apps/web
pnpm run typecheck
pnpm test
pnpm run build
pnpm run test:e2e
```

The deterministic local suites contain 23 Python tests and 3 frontend unit tests. CI also validates migration upgrade/rollback/re-upgrade, Docker builds, the production frontend build, and the desktop/mobile Playwright workflow.

## Scientific and data-rights boundary

- Synthetic fixtures remain labeled; public samples retain their required attribution.
- Missing values stay missing. Coordinates, pose, or confidence are never silently fabricated.
- Learned models remain data-gated until held-out evaluation beats a documented simple baseline.
- Experimental outputs carry provenance, parameters, uncertainty, and an abstention path.
- Private athlete data must not leave an authorized environment without permission and an appropriate data agreement.
- Video reconstruction, 3D, and near-live analysis remain unreleased until rights, calibration, validation, and operational controls exist.

Read [docs/model_limitations.md](docs/model_limitations.md) and the [research model cards](research/model_cards) before enabling experimental output for athletes.

## Repository map

```text
apps/web/                 React + TypeScript analyst and coaching application
services/api/             FastAPI, authentication, models, and versioned routes
services/worker/          Durable import, analysis, scenario, and report worker
packages/football_core/   Canonical schema, adapters, quality, and geometry
packages/intelligence/    Replaceable scientific baselines and abstention
packages/reports/         Safe HTML/CSV evidence reports
research/                 Configurations, model cards, and experiment contracts
tests/                    Unit, integration, smoke, and synthetic fixtures
infra/                    Migrations, Compose, and deployment configuration
docs/                     Architecture, API, operations, and limitations
scripts/                  Acquisition, import, training, evaluation, and backup
dist/                     Independently deployable static analyst preview
```

## Security and deployment

Development authentication is intentionally obvious and must not be exposed. Production requires a reviewed OIDC-aware proxy, TLS, managed secrets, restricted CORS, private storage, and tested retention/backup controls. Read [SECURITY.md](SECURITY.md) and [docs/operations.md](docs/operations.md) before deployment.

## Project status

OmniPitch is at **v0.4.0**. The engineering baseline is functional and tested; research capabilities remain bounded by the gates above. See [CHANGELOG.md](CHANGELOG.md), [ROADMAP.md](ROADMAP.md), and [docs/release_status.md](docs/release_status.md) for the exact release surface.

## License

Licensed under the [Apache License 2.0](LICENSE). Third-party data and software retain their own terms; see [ATTRIBUTION.md](ATTRIBUTION.md) and [docs/licenses.md](docs/licenses.md).
