from __future__ import annotations

from math import pi

import pytest
from football_core.geometry import Point2D, point_segment_distance, wrap_angle
from football_core.normalization import ClockConvention, CoordinateConvention, Normalizer


def test_point_segment_distance_clamps_to_segment() -> None:
    assert point_segment_distance(Point2D(5, 3), Point2D(0, 0), Point2D(4, 0)) == pytest.approx((10) ** 0.5)


def test_angle_wrap_handles_boundary() -> None:
    assert wrap_angle(pi) == pytest.approx(-pi)
    assert wrap_angle(5 * pi) == pytest.approx(-pi)


def test_normalizer_preserves_null_and_converts_clock() -> None:
    normalizer = Normalizer(105, 68, CoordinateConvention.TOP_LEFT_UNIT, ClockConvention.PERIOD_RELATIVE_SECONDS)
    assert normalizer.coordinates(None, 0.5) == (None, None)
    x, y = normalizer.coordinates(0.5, 0.5)
    assert x == pytest.approx(0)
    assert y == pytest.approx(0)
    assert normalizer.period_time_ms(1, 1.234) == 1234
