"""Streaming adapter for user-mapped tracking CSV files."""

from __future__ import annotations

import csv
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from football_core.canonical import EntityType, TrackingSample
from football_core.normalization import Normalizer


@dataclass(frozen=True, slots=True)
class CsvTrackingMapping:
    period: str
    time: str
    entity_id: str
    entity_type: str
    x: str
    y: str
    z: str | None = None
    observed: str | None = None
    interpolated: str | None = None
    quality: str | None = None


def _nullable_float(value: str | None) -> float | None:
    if value is None or not value.strip():
        return None
    return float(value)


def _bool(value: str | None, default: bool) -> bool:
    if value is None or not value.strip():
        return default
    lowered = value.strip().lower()
    if lowered in {"1", "true", "yes", "observed"}:
        return True
    if lowered in {"0", "false", "no", "interpolated"}:
        return False
    raise ValueError(f"invalid boolean value: {value!r}")


def iter_csv_tracking(
    path: str | Path,
    *,
    match_id: str,
    mapping: CsvTrackingMapping,
    normalizer: Normalizer,
    max_rows: int | None = None,
) -> Iterator[TrackingSample]:
    """Stream rows; blank positions remain null and are never coerced to zero."""

    with Path(path).open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {mapping.period, mapping.time, mapping.entity_id, mapping.entity_type, mapping.x, mapping.y}
        missing = required.difference(reader.fieldnames or ())
        if missing:
            raise ValueError(f"missing mapped columns: {sorted(missing)}")
        for index, row in enumerate(reader):
            if max_rows is not None and index >= max_rows:
                break
            period = int(row[mapping.period])
            t_ms = normalizer.period_time_ms(period, float(row[mapping.time]))
            x_m, y_m = normalizer.coordinates(_nullable_float(row.get(mapping.x)), _nullable_float(row.get(mapping.y)))
            raw_type = row[mapping.entity_type].strip().lower()
            try:
                entity_type = EntityType(raw_type)
            except ValueError:
                entity_type = EntityType.UNKNOWN
            observed = _bool(row.get(mapping.observed) if mapping.observed else None, True)
            interpolated = _bool(row.get(mapping.interpolated) if mapping.interpolated else None, False)
            if observed and interpolated:
                raise ValueError(f"row {index + 2}: sample cannot be observed and interpolated")
            yield TrackingSample(
                match_id=match_id,
                period=period,
                t_ms=t_ms,
                entity_id=row[mapping.entity_id].strip(),
                entity_type=entity_type,
                x_m=x_m,
                y_m=y_m,
                z_m=_nullable_float(row.get(mapping.z)) if mapping.z else None,
                observed=observed,
                interpolated=interpolated,
                quality=_nullable_float(row.get(mapping.quality)) if mapping.quality else None,
            )
