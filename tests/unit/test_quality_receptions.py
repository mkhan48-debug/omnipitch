from __future__ import annotations

from football_core.canonical import EntityType, PlayerState, TrackingFrame, TrackingSample
from football_core.quality import assess_tracking_quality
from football_core.receptions import ReceptionConfig, detect_receptions


def test_missing_pose_forces_visibility_abstention() -> None:
    rows = [TrackingSample("m", 1, index * 100, "p", EntityType.PLAYER, 0.0, 0.0) for index in range(10)]
    report = assess_tracking_quality(rows, pitch_length_m=105, pitch_width_m=68, pose_coverage=0)
    assert report.eligibility.replay
    assert report.eligibility.pass_geometry
    assert not report.eligibility.pose_visibility
    assert "Pose-driven orientation must abstain" in report.warnings


def test_reception_detector_requires_sustained_control() -> None:
    frames = []
    for t_ms in (0, 100, 200, 300, 400):
        frames.append(
            TrackingFrame(
                "m",
                1,
                t_ms,
                (PlayerState("p", "a", 0, 0, 0, 0),),
                0.2,
                0.1,
                0,
                0,
            )
        )
    events = detect_receptions(frames, ReceptionConfig(minimum_control_ms=250))
    assert len(events) == 1
    assert events[0].receiver_id == "p"
    assert events[0].source == "tracking_heuristic"
