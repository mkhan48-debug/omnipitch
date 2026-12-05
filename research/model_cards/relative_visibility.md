# Model card: relative visibility 0.2

## Intended use

Sensitivity analysis of whether a target lies within an assumed pose-derived horizontal field, with distance and simple ray occlusion.

## Output semantics

An uncalibrated relative score and Monte Carlo sensitivity interval. It is not attention, recognition, gaze, or a statement that a player saw/failed to see a target.

## Gating

Requires causal head orientation, circular spread, acceptable landmarks/errors, target geometry, and coverage. Missing or ambiguous orientation returns null with a reason. Movement-heading proxy is a separate weaker source.

## Limitations

Field-of-view width, boundary softness, distance recognition, pose-error distribution, and occlusion are assumptions. Provider p90 errors are not treated as Gaussian standard deviations. Calibration requires independent observation labels.
