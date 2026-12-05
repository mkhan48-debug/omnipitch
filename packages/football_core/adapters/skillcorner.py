"""Streaming SkillCorner Open Data XY-tracking adapter.

The adapter follows the provider's published JSONL contract: 10 fps frames,
center-origin metre coordinates, ``player_data`` and ``ball_data``.  It does
not assume body-pose frame ratios or fabricate identities for missing rows.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path

from football_core.canonical import EntityType, TrackingSample

_TIMESTAMP = re.compile(r"^(\d+):(\d{2}):(\d{2})(?:\.(\d+))?$")


def parse_skillcorner_timestamp_ms(value: str) -> int:
    match = _TIMESTAMP.fullmatch(value)
    if not match:
        raise ValueError(f"invalid SkillCorner timestamp: {value!r}")
    hours, minutes, seconds = (int(match.group(index)) for index in (1, 2, 3))
    if minutes >= 60 or seconds >= 60:
        raise ValueError(f"invalid SkillCorner timestamp: {value!r}")
    fraction = (match.group(4) or "0")[:3].ljust(3, "0")
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + int(fraction)


def iter_skillcorner_tracking(
    path: str | Path,
    *,
    match_id: str,
    max_line_bytes: int = 2_000_000,
    max_frames: int | None = None,
) -> Iterator[TrackingSample]:
    """Stream one JSON object per line with bounded record size."""

    frame_count = 0
    with Path(path).open("rb") as source:
        for line_number, raw_line in enumerate(source, start=1):
            if len(raw_line) > max_line_bytes:
                raise ValueError(f"line {line_number} exceeds max_line_bytes")
            if not raw_line.strip():
                continue
            row = json.loads(raw_line)
            period = row.get("period")
            timestamp = row.get("timestamp")
            if period is None or timestamp is None:
                continue
            if max_frames is not None and frame_count >= max_frames:
                break
            frame_count += 1
            t_ms = parse_skillcorner_timestamp_ms(timestamp)
            for player in row.get("player_data") or ():
                detected = player.get("is_detected")
                yield TrackingSample(
                    match_id=match_id,
                    period=int(period),
                    t_ms=t_ms,
                    entity_id=str(player["player_id"]),
                    entity_type=EntityType.PLAYER,
                    x_m=player.get("x"),
                    y_m=player.get("y"),
                    observed=detected is True,
                    interpolated=detected is False,
                    quality=None,
                )
            ball = row.get("ball_data") or {}
            ball_detected = ball.get("is_detected")
            yield TrackingSample(
                match_id=match_id,
                period=int(period),
                t_ms=t_ms,
                entity_id="ball",
                entity_type=EntityType.BALL,
                x_m=ball.get("x"),
                y_m=ball.get("y"),
                z_m=ball.get("z"),
                observed=ball_detected is True,
                interpolated=ball_detected is False,
                quality=None,
            )
