from __future__ import annotations

import json

from football_core.adapters.skillcorner import iter_skillcorner_tracking, parse_skillcorner_timestamp_ms


def test_skillcorner_timestamp_and_stream(tmp_path) -> None:
    assert parse_skillcorner_timestamp_ms("01:02:03.40") == 3_723_400
    path = tmp_path / "tracking.jsonl"
    rows = [
        {"frame": 0, "timestamp": None, "period": None, "player_data": [], "ball_data": {}},
        {
            "frame": 10,
            "timestamp": "00:00:00.10",
            "period": 1,
            "player_data": [{"x": 1.2, "y": -3.4, "player_id": 7, "is_detected": False}],
            "ball_data": {"x": None, "y": None, "z": None, "is_detected": None},
        },
    ]
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    samples = list(iter_skillcorner_tracking(path, match_id="m"))
    assert len(samples) == 2
    assert samples[0].interpolated and not samples[0].observed
    assert samples[1].x_m is None and not samples[1].observed
