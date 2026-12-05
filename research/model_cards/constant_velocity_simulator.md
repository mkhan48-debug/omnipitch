# Model card: short-horizon simulator 0.2

## Intended use

Generate reproducible 0.5–3 second conditional trajectory baselines for supported scenarios.

## Method

Constant velocity with seeded bounded acceleration noise, individual speed caps, and pitch-boundary intervention. Up to 256 rollouts; 64 default. Result stores representative trajectories and intervention counts.

## Output semantics

Every result is `simulated`. It is a baseline forecast distribution, not a causal alternate history. No scoring probability or long-horizon claim is emitted.

## Evaluation status

Deterministic seed, pitch bounds, speed limits, and horizon tests pass. ADE/FDE, interval coverage, tactical realism, and comparison with learned interaction models require held-out match data.
