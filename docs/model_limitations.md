# Model limitations and release gates

## Universal language rules

OmniPitch never says a player definitely saw, ignored, intended, should have known, or would have achieved an unobserved outcome. Preferred terms include “modeled relative visibility,” “potentially outside the modeled field,” “model-supported alternative,” and “conditional simulation.”

## Orientation and visibility

Head orientation is a pose-derived direction proxy, not eye gaze or attention. The head-axis function abstains on missing/high-error/degenerate landmarks and unresolved left/right ambiguity. The circular filter uses only past samples. Relative visibility combines a soft assumed field, distance recognition, occlusion geometry, and Monte Carlo sensitivity. It is deliberately marked uncalibrated without independent observation labels.

The two published pose matches cannot establish league-wide generalization. Missing pose must disable pose-driven UI. Movement direction is a weaker opt-in proxy and must never be relabeled as gaze.

## Belief and scan value

Belief is a possible information-state model, not a reconstructed mind. Last-observed constant velocity and exponential memory are assumptions. The player policy never receives analyst tracking truth as hidden state. Expected scan value is validated first against tractable discrete information problems; real-football recommendations stay experimental until independent data and coaching evaluation support them.

## Passing and utility

The shipped pass score is physical geometry. It does not use an unvalidated logistic model and therefore is not a completion probability. The training script labels only realized passes, holds out an entire match, compares a distance-only baseline, and emits JSON coefficients. One held-out match is still descriptive. Alternatives outside the evaluated domain abstain.

Possession utility remains unavailable until completion and state-value models share a defined horizon/unit and pass held-out evaluation. No regret is calculated when actual or alternative actions are unsupported.

## Simulation

The baseline predicts 0.5–3 seconds with constant velocity plus bounded acceleration noise, speed caps, and pitch constraints. Seed/config repeats exactly. Representative trajectories summarize a distribution; they are not causal alternate histories. Constraint interventions and uncertainty growth must remain visible. No unsupported scoring probability or 30-second extrapolation is emitted.

## Aggregation

Profiles show denominators, coverage, filters, and underlying decisions. Cross-player comparison is suppressed below a configurable eligible sample and must additionally match role/source/domain. OmniPitch does not automate recruitment or selection.

## Release evidence required

- Orientation: independently annotated circular error and rater agreement by held-out match.
- Visibility: Brier/calibration only with appropriate observation labels; otherwise sensitivity/geometry tests.
- Reception: independently annotated precision/recall with timestamp tolerance.
- Passing: match-held-out log loss, Brier, calibration, coverage, and distance-only baseline.
- Forecast: ADE/FDE, interval coverage, physical violations, and constant-velocity baseline.
- Coaching: approved, consented, pre-registered pilot measuring task accuracy/response time with intervals.

Until those gates are met, the UI badges remain baseline/experimental/abstain.
