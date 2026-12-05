# Architecture

OmniPitch is a modular monolith with one API and one independently scalable worker. This keeps authorization and scientific contracts centralized while imports and simulations stay off request threads.

```text
React/Vite web
      │ HTTPS /api/v1
      ▼
FastAPI ─────────────── PostgreSQL
  │                         │
  │ job reference           │ metadata, memberships,
  ▼                         │ results, audit and job state
Redis queue                 │
  │                         │
  ▼                         │
Worker ─────────────────────┘
  │
  ├─ private staging (verified source bundles)
  └─ artifact storage (local in development; S3-compatible in deployment)
```

## Boundaries

- `football_core` owns provider-neutral units, clock/coordinate conventions, quality, and adapters.
- `intelligence` depends on canonical types, not provider schemas or web frameworks.
- `app` owns persistence, access control, OpenAPI, audit, and bounded resource delivery.
- `omnipitch_worker` owns long transactions and repeatable jobs. Database state is authoritative; Redis is a wake-up channel.
- `reports` escapes user content and keeps moment/model/evidence identifiers attached.

## Request and job lifecycle

1. The identity proxy authenticates the subject. The API verifies workspace membership for the requested resource.
2. A mutating request validates an idempotency key and writes the domain record plus queued job atomically.
3. Redis receives only the job ID. If publication is temporarily unavailable, the worker’s database poll still finds queued work.
4. The worker locks one job, increments its bounded attempt count, heartbeats progress, and commits the final result atomically.
5. The client polls authorized job/scenario/report state. Errors carry code, message, retryability, and request ID.

## Data flow

Raw provider files remain immutable in private staging for the configured retention period. Import descriptors hold per-file and aggregate SHA-256 values. The adapter streams frames and never turns null positions into zero. Canonical coordinates are center-origin metres; period-relative milliseconds are explicit. Attack normalization is derived, never overwritten into source truth.

The current vertical slice indexes canonical frames in PostgreSQL to make the bounded API and sample deployment self-contained. Provider-scale deployments should move full tracking/pose partitions to immutable Parquet in object storage and retain chunk indexes/summaries in PostgreSQL. That storage promotion is an operational scale gate, not a change to the canonical contracts.

## Scientific flow

Provider events are preferred. Heuristic receptions retain source and confidence. All decision features stop at the decision timestamp. Tracking truth is analyst evidence, not silently substituted into a player belief. A capability gate determines whether the result may include geometry, pose orientation, relative visibility, belief, scan value, or simulation.

Every numeric prediction includes unit, estimate type, model version, coverage/eligibility, and uncertainty or interval. When the required evidence is absent the result is null with a reason; the frontend renders an abstention.

## Scaling

Start with one API service and one worker. Add worker processes only after profiling queue age and memory. Cap import size, pages, frame windows, scenarios, and rollouts. GPU workers are separate only when a validated model demonstrates need. Do not retrain on requests.
