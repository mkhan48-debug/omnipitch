"""Tracking-data quality and feature-eligibility assessment."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import hypot

from .canonical import TrackingSample


@dataclass(frozen=True, slots=True)
class Eligibility:
    replay: bool
    pass_geometry: bool
    pose_visibility: bool
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class DataQualityReport:
    total_samples: int
    position_coverage: float
    observed_coverage: float
    interpolated_coverage: float
    out_of_bounds_count: int
    implausible_speed_count: int
    duplicate_key_count: int
    eligibility: Eligibility
    warnings: tuple[str, ...]


def assess_tracking_quality(
    samples: Iterable[TrackingSample],
    *,
    pitch_length_m: float,
    pitch_width_m: float,
    max_player_speed_mps: float = 12.5,
    has_events: bool = True,
    pose_coverage: float = 0.0,
    minimum_replay_coverage: float = 0.8,
) -> DataQualityReport:
    """Assess a bounded sample collection without inventing missing positions."""

    rows = tuple(samples)
    if not rows:
        eligibility = Eligibility(False, False, False, ("no_tracking_samples",))
        return DataQualityReport(0, 0.0, 0.0, 0.0, 0, 0, 0, eligibility, ("No tracking samples supplied",))
    if pitch_length_m <= 0 or pitch_width_m <= 0:
        raise ValueError("pitch dimensions must be positive")

    positioned = [sample for sample in rows if sample.has_position]
    observed = [sample for sample in rows if sample.observed and sample.has_position]
    interpolated = [sample for sample in rows if sample.interpolated and sample.has_position]
    half_length, half_width = pitch_length_m / 2, pitch_width_m / 2
    out_of_bounds = sum(
        abs(sample.x_m) > half_length + 1 or abs(sample.y_m) > half_width + 1
        for sample in positioned
        if sample.x_m is not None and sample.y_m is not None
    )
    keys: set[tuple[str, int, int, str]] = set()
    duplicates = 0
    for sample in rows:
        key = (sample.match_id, sample.period, sample.t_ms, sample.entity_id)
        duplicates += int(key in keys)
        keys.add(key)

    implausible = 0
    last_by_entity: dict[tuple[int, str], TrackingSample] = {}
    for sample in sorted(rows, key=lambda row: (row.period, row.entity_id, row.t_ms)):
        key = (sample.period, sample.entity_id)
        previous = last_by_entity.get(key)
        if previous and previous.has_position and sample.has_position and sample.t_ms > previous.t_ms:
            dt = (sample.t_ms - previous.t_ms) / 1000
            speed = hypot(sample.x_m - previous.x_m, sample.y_m - previous.y_m) / dt  # type: ignore[operator]
            implausible += int(speed > max_player_speed_mps)
        last_by_entity[key] = sample

    total = len(rows)
    coverage = len(positioned) / total
    reasons: list[str] = []
    replay = coverage >= minimum_replay_coverage and out_of_bounds == 0
    if coverage < minimum_replay_coverage:
        reasons.append("insufficient_tracking_coverage")
    if out_of_bounds:
        reasons.append("out_of_bounds_positions")
    if duplicates:
        reasons.append("duplicate_frame_entity_keys")
    pass_geometry = replay and has_events
    if not has_events:
        reasons.append("events_unavailable")
    pose_visibility = replay and pose_coverage >= 0.5
    if pose_coverage < 0.5:
        reasons.append("insufficient_pose_coverage")
    warnings = []
    if interpolated:
        warnings.append("Interpolated samples must be displayed with distinct styling")
    if implausible:
        warnings.append("Physically implausible speeds detected")
    if pose_coverage == 0:
        warnings.append("Pose-driven orientation must abstain")
    return DataQualityReport(
        total,
        coverage,
        len(observed) / total,
        len(interpolated) / total,
        out_of_bounds,
        implausible,
        duplicates,
        Eligibility(replay, pass_geometry, pose_visibility, tuple(reasons)),
        tuple(warnings),
    )
