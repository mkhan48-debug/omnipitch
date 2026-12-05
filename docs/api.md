# API contract

Base path: `/api/v1`. OpenAPI/Swagger: `/docs`. Every response includes `X-Request-ID`; structured failures use `error.code`, `message`, `details`, and `request_id`.

## Authentication

Production expects a verified OIDC subject from a trusted proxy. Every resource query then validates workspace membership and role. The default `dev-owner` identity exists only in development/test.

## Routes

| Method | Route | Role/behavior |
|---|---|---|
| GET | `/health`, `/ready` | Liveness and database readiness |
| GET | `/workspaces` | Membership-visible workspaces |
| POST | `/workspaces/{id}/imports` | Analyst+; validated internal descriptor, 202 job |
| GET/POST | `/jobs/{id}`, `/jobs/{id}/cancel` | Authorized status/cancel |
| GET | `/matches` | Paginated; requires `workspace_id`; optional team/provider |
| GET | `/matches/{id}` | Metadata, roster, quality, capabilities |
| GET | `/matches/{id}/frames` | Required period/start/end; maximum 30-second window by default |
| GET | `/matches/{id}/events` | Paginated and filterable |
| POST | `/matches/{id}/analyses` | Analyst+; idempotent version/config/input tuple |
| GET | `/analyses/{id}` | Run status/version/config hashes |
| GET | `/analyses/{id}/decisions` | Paginated/filterable evidence records |
| GET | `/decisions/{id}` | Actual action, alternatives, uncertainty, evidence, warnings |
| POST | `/decisions/{id}/scenarios` | Analyst+; bounded settings and seed; unsupported observation changes rejected |
| GET | `/scenarios/{id}` | Status and simulated distribution/trajectory summary |
| GET | `/players/{id}/trends` | Counts, coverage, minimum-sample gate, underlying decisions |
| POST/GET | `/bookmarks` | Coach+ create; member list |
| POST/GET | `/assignments` | Coach+ create; players see only their assignments |
| POST | `/assignments/{id}/attempts` | Choice, response time, reflection |
| POST/GET | `/reports`, `/reports/{id}` | Coach+ queue; authorized state |
| GET | `/reports/{id}/artifact` | Authorized protected artifact delivery |
| DELETE | `/matches/{id}` | Admin+ soft hide, audit, queued purge |

## Idempotency

Use `Idempotency-Key` on imports, scenarios, reports, and deletion. Analyses additionally deduplicate input hash + config hash + model version. Reusing a key returns the existing job; it does not start another expensive computation.

## Bounds

Pages default to at most 200 items. Frame windows default to at most 30,000 ms. Scenarios accept 8–256 rollouts, 0.5–3 second effective baseline horizons, bounded pass/scan/reaction settings, and a signed 32-bit seed. These are server constraints, not only UI controls.

## Result semantics

`estimated` is a model output, `simulated` is a conditional rollout, and `missing` includes an eligibility reason. Geometric feasibility uses `relative_score`; it is not a probability. Visibility remains a relative score unless observation-label validation enables calibration.
