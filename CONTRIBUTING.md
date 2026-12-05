# Contributing to OmniPitch

Thank you for improving OmniPitch. Contributions should preserve its central contract: analytical outputs must be traceable, bounded, and honest about missing evidence.

## Before opening a change

1. Search existing issues and open a focused proposal for substantial product, schema, or research changes.
2. Do not include private match footage, athlete records, access tokens, or data without redistribution rights.
3. For analytical changes, state the evidence used, simple baseline, validation split, uncertainty behavior, and abstention conditions.
4. Keep unrelated refactors out of the same pull request.

## Local setup

```sh
cp .env.example .env
make setup
make migrate
make test
```

For the web application:

```sh
cd apps/web
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm test
pnpm run build
```

## Pull-request checklist

- Tests cover the changed behavior and failure path.
- Tenant authorization is preserved for every new resource lookup.
- New outputs declare provenance and one of: measured, estimated, simulated, experimental, or unavailable.
- Schemas, model cards, data dictionary, and API documentation are updated when their contracts change.
- The UI remains keyboard accessible, responsive, and usable with reduced motion.
- No generated secrets, private data, caches, local databases, or provider files are committed.
- `ruff`, `pytest`, TypeScript, frontend unit tests, and production builds pass.

## Commit and review style

Use small, imperative commits and explain the user-visible result in the pull request. Reviewers may request an evaluation receipt or migration rollback proof for changes that affect scientific or persistence contracts.

By contributing, you agree that your work is licensed under the repository's Apache License 2.0.
