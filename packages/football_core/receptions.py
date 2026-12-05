"""Causal heuristic reception detector for tracking-only sources."""

from __future__ import annotations

from dataclasses import dataclass
from math import hypot
from uuid import NAMESPACE_URL, uuid5

from .canonical import FootballEvent, TrackingFrame


@dataclass(frozen=True, slots=True)
class ReceptionConfig:
    control_radius_m: float = 1.8
    max_relative_speed_mps: float = 7.0
    minimum_control_ms: int = 250
    release_gap_ms: int = 180


def _candidate(frame: TrackingFrame, config: ReceptionConfig) -> str | None:
    if not frame.has_ball:
        return None
    ball_speed_x = frame.ball_vx_mps or 0.0
    ball_speed_y = frame.ball_vy_mps or 0.0
    options: list[tuple[float, str]] = []
    for player in frame.players:
        if not player.active or not player.has_position:
            continue
        separation = hypot(player.x_m - frame.ball_x_m, player.y_m - frame.ball_y_m)  # type: ignore[operator]
        if separation > config.control_radius_m:
            continue
        if player.vx_mps is not None and player.vy_mps is not None:
            relative_speed = hypot(player.vx_mps - ball_speed_x, player.vy_mps - ball_speed_y)
            if relative_speed > config.max_relative_speed_mps:
                continue
        options.append((separation, player.player_id))
    return min(options)[1] if options else None


def detect_receptions(frames: list[TrackingFrame], config: ReceptionConfig = ReceptionConfig()) -> list[FootballEvent]:
    """Detect stable control transitions using only current and past frames.

    A player becomes a receiver only after remaining the nearest plausible
    controller for ``minimum_control_ms``.  The event timestamp is the first
    frame of that run and the confidence is a heuristic score, not a measured
    provider label.
    """

    if not frames:
        return []
    ordered = sorted(frames, key=lambda frame: (frame.period, frame.t_ms))
    events: list[FootballEvent] = []
    stable_owner: str | None = None
    run_owner: str | None = None
    run_start_ms = 0
    run_period = ordered[0].period
    last_candidate_ms = -10**9
    for frame in ordered:
        candidate = _candidate(frame, config)
        if candidate is None:
            if frame.t_ms - last_candidate_ms >= config.release_gap_ms:
                run_owner = None
            continue
        last_candidate_ms = frame.t_ms
        if candidate != run_owner or frame.period != run_period:
            run_owner, run_start_ms, run_period = candidate, frame.t_ms, frame.period
            continue
        duration = frame.t_ms - run_start_ms
        if duration < config.minimum_control_ms or candidate == stable_owner:
            continue
        previous_owner = stable_owner
        stable_owner = candidate
        event_key = f"{frame.match_id}:{frame.period}:{run_start_ms}:{candidate}"
        confidence = min(0.95, 0.55 + duration / max(1000, config.minimum_control_ms * 4) * 0.4)
        events.append(
            FootballEvent(
                event_id=str(uuid5(NAMESPACE_URL, event_key)),
                match_id=frame.match_id,
                period=frame.period,
                start_ms=run_start_ms,
                end_ms=frame.t_ms,
                event_type="reception",
                actor_id=previous_owner,
                receiver_id=candidate,
                outcome="controlled",
                source="tracking_heuristic",
                confidence=confidence,
                evidence_ids=(f"frame:{frame.period}:{run_start_ms}", f"frame:{frame.period}:{frame.t_ms}"),
            )
        )
    return events
