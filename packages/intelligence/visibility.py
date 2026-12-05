"""Relative visibility geometry; scores are not attention probabilities."""

from __future__ import annotations

import random
from dataclasses import dataclass
from math import atan2, exp, hypot, pi


def _wrap(angle: float) -> float:
    return (angle + pi) % (2 * pi) - pi


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1 / (1 + exp(-value))
    value_exp = exp(value)
    return value_exp / (1 + value_exp)


@dataclass(frozen=True, slots=True)
class Target:
    entity_id: str
    x_m: float
    y_m: float
    radius_m: float = 0.35


@dataclass(frozen=True, slots=True)
class VisibilityEstimate:
    target_id: str
    score: float | None
    sensitivity_interval: tuple[float, float] | None
    eligible: bool
    reason: str | None
    estimate_type: str = "estimated_relative_score"
    calibrated: bool = False
    model_version: str = "relative-visibility-0.2"


def _point_segment_distance(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> tuple[float, float]:
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    if denom == 0:
        return hypot(px - ax, py - ay), 0.0
    ratio = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    return hypot(px - (ax + ratio * dx), py - (ay + ratio * dy)), ratio


def _occlusion_probability(observer_xy: tuple[float, float], target: Target, occluders: tuple[Target, ...]) -> float:
    ox, oy = observer_xy
    target_distance = hypot(target.x_m - ox, target.y_m - oy)
    if target_distance < 1e-9:
        return 0.0
    blockers = 0.0
    for blocker in occluders:
        if blocker.entity_id == target.entity_id:
            continue
        distance, ratio = _point_segment_distance(blocker.x_m, blocker.y_m, ox, oy, target.x_m, target.y_m)
        if 0.05 < ratio < 0.95 and distance < blocker.radius_m + target.radius_m:
            blockers += (1 - distance / max(blocker.radius_m + target.radius_m, 1e-6)) * (1 - ratio * 0.35)
    return max(0.0, min(0.9, blockers * 0.55))


def estimate_relative_visibility(
    *,
    observer_xy: tuple[float, float],
    target: Target,
    orientation_rad: float | None,
    orientation_spread_rad: float | None,
    occluders: tuple[Target, ...] = (),
    field_of_view_rad: float = 2.1,
    boundary_softness_rad: float = 0.18,
    samples: int = 512,
    seed: int = 42,
) -> VisibilityEstimate:
    if orientation_rad is None or orientation_spread_rad is None:
        return VisibilityEstimate(target.entity_id, None, None, False, "orientation_unavailable")
    if not 0 < field_of_view_rad <= 2 * pi or boundary_softness_rad <= 0 or samples < 32:
        raise ValueError("invalid visibility configuration")
    dx, dy = target.x_m - observer_xy[0], target.y_m - observer_xy[1]
    distance = hypot(dx, dy)
    if distance < 0.05:
        return VisibilityEstimate(target.entity_id, 1.0, (1.0, 1.0), True, None)
    bearing = atan2(dy, dx)
    recognition = 1 / (1 + (distance / 45.0) ** 2)
    occlusion = _occlusion_probability(observer_xy, target, occluders)
    rng = random.Random(seed)
    values: list[float] = []
    for _ in range(samples):
        theta = _wrap(rng.gauss(orientation_rad, max(0.01, orientation_spread_rad)))
        angular = abs(_wrap(bearing - theta))
        field_score = _sigmoid((field_of_view_rad / 2 - angular) / boundary_softness_rad)
        values.append(field_score * recognition * (1 - occlusion))
    values.sort()
    mean = sum(values) / len(values)
    low = values[max(0, int(len(values) * 0.05) - 1)]
    high = values[min(len(values) - 1, int(len(values) * 0.95))]
    return VisibilityEstimate(target.entity_id, mean, (low, high), True, None)
