"""Numerically stable 2D football geometry helpers."""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, hypot, pi


@dataclass(frozen=True, slots=True)
class Point2D:
    x: float
    y: float


def distance(a: Point2D, b: Point2D) -> float:
    return hypot(a.x - b.x, a.y - b.y)


def point_segment_distance(point: Point2D, start: Point2D, end: Point2D) -> float:
    dx, dy = end.x - start.x, end.y - start.y
    denom = dx * dx + dy * dy
    if denom == 0:
        return distance(point, start)
    ratio = max(0.0, min(1.0, ((point.x - start.x) * dx + (point.y - start.y) * dy) / denom))
    return hypot(point.x - (start.x + ratio * dx), point.y - (start.y + ratio * dy))


def wrap_angle(angle_rad: float) -> float:
    """Wrap an angle to [-pi, pi), including very large inputs."""

    return (angle_rad + pi) % (2 * pi) - pi


def bearing(start: Point2D, end: Point2D) -> float:
    return atan2(end.y - start.y, end.x - start.x)
