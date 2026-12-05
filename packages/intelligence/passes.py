"""Ground-pass physical-feasibility baseline."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import exp, hypot


@dataclass(frozen=True, slots=True)
class PassCandidate:
    receiver_id: str
    receiver_x_m: float
    receiver_y_m: float
    receiver_vx_mps: float = 0.0
    receiver_vy_mps: float = 0.0
    active: bool = True


@dataclass(frozen=True, slots=True)
class DefenderState:
    defender_id: str
    x_m: float
    y_m: float
    max_speed_mps: float = 7.5
    reaction_time_s: float = 0.5


@dataclass(frozen=True, slots=True)
class PassFeasibility:
    receiver_id: str
    score: float | None
    distance_m: float
    ball_arrival_s: float | None
    minimum_intercept_margin_s: float | None
    eligible: bool
    reason: str | None
    calibrated_probability: bool = False
    model_version: str = "ground-pass-geometry-0.4"


def _point_segment_distance(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> tuple[float, float]:
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    if denom == 0:
        return hypot(px - ax, py - ay), 0.0
    ratio = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    return hypot(px - (ax + ratio * dx), py - (ay + ratio * dy)), ratio


def enumerate_ground_passes(
    *,
    passer_xy: tuple[float, float],
    teammates: Iterable[PassCandidate],
    defenders: Iterable[DefenderState],
    pass_speed_mps: float = 18.0,
    receiver_max_speed_mps: float = 7.0,
    pitch_length_m: float = 105.0,
    pitch_width_m: float = 68.0,
) -> list[PassFeasibility]:
    if pass_speed_mps <= 0 or receiver_max_speed_mps <= 0:
        raise ValueError("speeds must be positive")
    results: list[PassFeasibility] = []
    defenders = tuple(defenders)
    for receiver in teammates:
        distance = hypot(receiver.receiver_x_m - passer_xy[0], receiver.receiver_y_m - passer_xy[1])
        if not receiver.active:
            results.append(PassFeasibility(receiver.receiver_id, None, distance, None, None, False, "receiver_inactive"))
            continue
        if abs(receiver.receiver_x_m) > pitch_length_m / 2 or abs(receiver.receiver_y_m) > pitch_width_m / 2:
            results.append(PassFeasibility(receiver.receiver_id, None, distance, None, None, False, "receiver_outside_pitch"))
            continue
        if distance < 1.0 or distance > 55.0:
            results.append(PassFeasibility(receiver.receiver_id, None, distance, None, None, False, "unsupported_pass_distance"))
            continue
        arrival = distance / pass_speed_mps
        lead_x = receiver.receiver_x_m + receiver.receiver_vx_mps * min(arrival, 1.0) * 0.55
        lead_y = receiver.receiver_y_m + receiver.receiver_vy_mps * min(arrival, 1.0) * 0.55
        receiver_reach = hypot(lead_x - receiver.receiver_x_m, lead_y - receiver.receiver_y_m) / receiver_max_speed_mps
        if receiver_reach > arrival + 0.35:
            results.append(PassFeasibility(receiver.receiver_id, None, distance, arrival, None, False, "receiver_cannot_reach_lead_point"))
            continue
        margins: list[float] = []
        for defender in defenders:
            lane_distance, ratio = _point_segment_distance(defender.x_m, defender.y_m, passer_xy[0], passer_xy[1], lead_x, lead_y)
            ball_time_at_projection = arrival * ratio
            defender_time = defender.reaction_time_s + lane_distance / max(defender.max_speed_mps, 0.1)
            margins.append(defender_time - ball_time_at_projection)
        margin = min(margins) if margins else 3.0
        # A relative physical score only.  No historical calibration is implied.
        lane_term = 1 / (1 + exp(-3.0 * (margin - 0.1)))
        distance_term = exp(-max(0.0, distance - 18.0) / 48.0)
        score = max(0.0, min(1.0, lane_term * distance_term))
        results.append(PassFeasibility(receiver.receiver_id, score, distance, arrival, margin, True, None))
    return sorted(results, key=lambda row: (row.score is None, -(row.score or 0.0), row.distance_m))
