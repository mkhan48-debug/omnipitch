"""Provider coordinate and clock normalization.

Raw values are never overwritten.  Adapters should retain the original row and
store these normalized outputs alongside it.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class CoordinateConvention(StrEnum):
    CENTER_METERS = "center_meters"
    TOP_LEFT_METERS = "top_left_meters"
    TOP_LEFT_UNIT = "top_left_unit"
    TOP_LEFT_PERCENT = "top_left_percent"


class ClockConvention(StrEnum):
    PERIOD_RELATIVE_MS = "period_relative_ms"
    MATCH_ELAPSED_MS = "match_elapsed_ms"
    PERIOD_RELATIVE_SECONDS = "period_relative_seconds"


@dataclass(frozen=True, slots=True)
class Normalizer:
    pitch_length_m: float
    pitch_width_m: float
    coordinate_convention: CoordinateConvention
    clock_convention: ClockConvention = ClockConvention.PERIOD_RELATIVE_MS
    source_x_increases_left_to_right: bool = True
    source_y_increases_top_to_bottom: bool = True
    standard_period_ms: int = 45 * 60 * 1000

    def __post_init__(self) -> None:
        if self.pitch_length_m <= 0 or self.pitch_width_m <= 0:
            raise ValueError("pitch dimensions must be positive")

    def coordinates(self, x: float | None, y: float | None) -> tuple[float | None, float | None]:
        """Return center-origin meters while preserving missingness."""

        if x is None or y is None:
            return None, None
        if self.coordinate_convention is CoordinateConvention.CENTER_METERS:
            nx, ny = float(x), float(y)
        elif self.coordinate_convention is CoordinateConvention.TOP_LEFT_METERS:
            nx = float(x) - self.pitch_length_m / 2
            ny = float(y) - self.pitch_width_m / 2
        elif self.coordinate_convention is CoordinateConvention.TOP_LEFT_UNIT:
            nx = float(x) * self.pitch_length_m - self.pitch_length_m / 2
            ny = float(y) * self.pitch_width_m - self.pitch_width_m / 2
        elif self.coordinate_convention is CoordinateConvention.TOP_LEFT_PERCENT:
            nx = float(x) / 100 * self.pitch_length_m - self.pitch_length_m / 2
            ny = float(y) / 100 * self.pitch_width_m - self.pitch_width_m / 2
        else:  # pragma: no cover - defensive for future enum changes
            raise ValueError(f"unsupported convention: {self.coordinate_convention}")
        if not self.source_x_increases_left_to_right:
            nx = -nx
        if self.source_y_increases_top_to_bottom:
            ny = -ny
        return nx, ny

    def period_time_ms(self, period: int, raw_time: float | int) -> int:
        if period < 1 or raw_time < 0:
            raise ValueError("period and raw time must be non-negative")
        if self.clock_convention is ClockConvention.PERIOD_RELATIVE_MS:
            return round(raw_time)
        if self.clock_convention is ClockConvention.PERIOD_RELATIVE_SECONDS:
            return round(float(raw_time) * 1000)
        offset = (period - 1) * self.standard_period_ms
        period_value = round(raw_time) - offset
        if period_value < 0:
            raise ValueError("elapsed clock precedes requested period")
        return period_value

    @staticmethod
    def attack_normalized_x(x_m: float | None, attacking_direction: int) -> float | None:
        """Create a derived attack-normalized coordinate without changing raw truth."""

        if x_m is None:
            return None
        if attacking_direction not in (-1, 1):
            raise ValueError("attacking_direction must be -1 or 1")
        return x_m * attacking_direction
