# Data dictionary

## Conventions

- IDs: stable internal strings/UUIDs plus preserved provider IDs.
- Coordinates: metres, center origin, x along pitch length, y along width.
- Clock: explicit period plus period-relative `t_ms`/`start_ms`; never infer provider frame ratios globally.
- Missing values: null. Zero is a real coordinate/value and never a missing sentinel.
- Evidence: `observed`, `interpolated`, quality, capability, source, version, and evidence IDs remain attached.

## Metadata tables

| Table | Purpose | Critical fields/invariants |
|---|---|---|
| `workspaces` | Tenant and retention policy | Every private resource belongs to one workspace |
| `users` | Verified identity subject | `subject` unique; disabled users cannot authorize |
| `memberships` | Workspace role | Unique workspace/user; owner/admin/analyst/coach/player/viewer |
| `matches` | Source revision | Unique workspace/source hash/revision; pitch dimensions and capabilities explicit |
| `roster` | Match identity map | Unique match/player; provider ID, team, shirt, role, active intervals |
| `jobs` | Durable async state | Unique workspace/idempotency key; queued/running/succeeded/failed/cancelled |
| `audit_events` | Sensitive action trail | Actor, action, resource, request ID, timestamp |

## Evidence tables

| Table | Purpose | Critical fields/invariants |
|---|---|---|
| `tracking_frames` | Player/ball sample | Unique match/period/time/entity; observed and interpolated are distinct |
| `pose_frames` | Joint geometry | Joint error and observed state retained; z is `z_relative_m` |
| `events` | Provider or heuristic event | Source, confidence, actor/receiver, eligibility preserved |

## Analysis tables

| Table | Purpose | Critical fields/invariants |
|---|---|---|
| `analysis_runs` | Reproducible run | Unique match/input/config/model tuple; feature and model versions separate |
| `decisions` | Evidence-linked decision | Actual action, metrics, uncertainty, warnings, evidence IDs; no null-to-zero |
| `scenarios` | Changed action/observation | Fixed seed, simulator/config version, result explicitly simulated |

## Coaching/report tables

| Table | Purpose | Critical fields/invariants |
|---|---|---|
| `bookmarks` | Saved sequence | Bounded time window and frozen evidence state |
| `assignments` | Coach-authorized exercise | Workspace assignee, prompt, due/status, human feedback/override |
| `assignment_attempts` | Player response | Selected action and measured response time; no invented cognition score |
| `reports` | Versioned export | Filters, report version, warnings, protected artifact reference |

## Capability values

- `events`: event analysis only.
- `tracking`: spatial replay and geometric pass baseline.
- `tracking_pose`: pose geometry may be evaluated subject to coverage/error gates.
- `validated_observation`: separately consented/calibrated labels may support validation. This value is never inferred from pose alone.
