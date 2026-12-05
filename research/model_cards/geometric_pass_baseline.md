# Model card: ground-pass geometry 0.4

## Intended use

Rank physically plausible ground-pass lanes at one decision instant when authorized tracking and roster identity are available.

## Inputs

Passer/receiver/defender positions, active state, optional velocity, pitch dimensions, assumed ball speed, defender speed/reaction time. All features are causal.

## Output

`relative_score` plus distance, arrival time, intercept margin, eligibility, reason, model version, coverage, and sensitivity interval. It is not a calibrated completion probability.

## Exclusions

Inactive/out-of-pitch receivers, passes below 1 m or above 55 m, and unreachable lead points. Hold, dribble, shot, aerial passes, intent, and realized utility are not inferred.

## Evaluation status

Geometry/toy tests pass. No broad real-match calibration claim. A separate logistic baseline may be trained only from realized passes with match-held-out evaluation.
