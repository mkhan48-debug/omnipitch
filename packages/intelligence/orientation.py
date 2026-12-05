"""Causal circular orientation baseline with explicit abstention."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import atan2, cos, hypot, pi, sin


def wrap_angle(angle_rad: float) -> float:
    return (angle_rad + pi) % (2 * pi) - pi


@dataclass(frozen=True, slots=True)
class OrientationObservation:
    t_ms: int
    angle_rad: float | None
    quality: float
    source: str = "pose"

    def __post_init__(self) -> None:
        if self.t_ms < 0 or not 0 <= self.quality <= 1:
            raise ValueError("invalid orientation observation")


@dataclass(frozen=True, slots=True)
class OrientationEstimate:
    t_ms: int
    angle_rad: float | None
    circular_spread_rad: float | None
    source: str
    eligible: bool
    coverage: float
    reason: str | None
    model_version: str = "causal-circular-filter-0.2"


def causal_circular_filter(
    observations: Iterable[OrientationObservation],
    *,
    at_ms: int,
    lookback_ms: int = 600,
    minimum_quality: float = 0.25,
    minimum_samples: int = 2,
) -> OrientationEstimate:
    """Filter only samples at or before ``at_ms``; future frames are excluded."""

    if at_ms < 0 or lookback_ms <= 0:
        raise ValueError("invalid causal window")
    all_past = [row for row in observations if at_ms - lookback_ms <= row.t_ms <= at_ms]
    valid = [row for row in all_past if row.angle_rad is not None and row.quality >= minimum_quality]
    coverage = len(valid) / len(all_past) if all_past else 0.0
    if len(valid) < minimum_samples:
        return OrientationEstimate(at_ms, None, None, "missing", False, coverage, "insufficient_causal_pose_samples")
    weighted_x = sum(cos(row.angle_rad) * row.quality for row in valid)  # type: ignore[arg-type]
    weighted_y = sum(sin(row.angle_rad) * row.quality for row in valid)  # type: ignore[arg-type]
    total_weight = sum(row.quality for row in valid)
    resultant = hypot(weighted_x, weighted_y) / max(total_weight, 1e-12)
    if resultant < 0.15:
        return OrientationEstimate(at_ms, None, None, "pose", False, coverage, "orientation_samples_disagree")
    mean = atan2(weighted_y, weighted_x)
    # A bounded, descriptive spread—not a calibrated confidence interval.
    spread = min(pi, (2 * max(0.0, 1.0 - resultant)) ** 0.5)
    return OrientationEstimate(at_ms, wrap_angle(mean), spread, "pose", True, coverage, None)


def orientation_from_head_axis(
    *,
    left_xy: tuple[float, float] | None,
    right_xy: tuple[float, float] | None,
    movement_heading_rad: float | None,
    landmark_error_cm: float | None,
    max_error_cm: float = 35.0,
) -> tuple[float | None, float, str | None]:
    """Resolve the two-way head-axis ambiguity with movement as a weak hint.

    The result is a head-direction proxy, never eye gaze.  If no independent
    hint exists, the function abstains rather than selecting an arbitrary side.
    """

    if left_xy is None or right_xy is None:
        return None, 0.0, "missing_head_landmarks"
    if landmark_error_cm is None or landmark_error_cm > max_error_cm:
        return None, 0.0, "landmark_error_too_large_or_unknown"
    dx, dy = right_xy[0] - left_xy[0], right_xy[1] - left_xy[1]
    if hypot(dx, dy) < 0.02:
        return None, 0.0, "degenerate_head_axis"
    if movement_heading_rad is None:
        return None, 0.0, "head_axis_direction_ambiguous"
    candidate = wrap_angle(atan2(dy, dx) + pi / 2)
    opposite = wrap_angle(candidate + pi)
    chosen = candidate if abs(wrap_angle(candidate - movement_heading_rad)) <= abs(wrap_angle(opposite - movement_heading_rad)) else opposite
    quality = max(0.0, min(1.0, 1.0 - landmark_error_cm / max_error_cm))
    return chosen, quality, None
