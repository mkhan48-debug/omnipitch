"""Canonical, provider-neutral football data primitives for OmniPitch.

This package deliberately preserves missing values.  A missing coordinate is
``None`` and is never silently replaced by zero.
"""

from .canonical import (
    CapabilityTier,
    EntityType,
    EstimateType,
    EvidenceMetadata,
    FootballEvent,
    MatchMetadata,
    MetricEstimate,
    PlayerState,
    TrackingFrame,
    TrackingSample,
)
from .geometry import Point2D, distance, point_segment_distance, wrap_angle
from .normalization import ClockConvention, CoordinateConvention, Normalizer
from .quality import DataQualityReport, Eligibility, assess_tracking_quality
from .receptions import ReceptionConfig, detect_receptions

__all__ = [
    "CapabilityTier",
    "ClockConvention",
    "CoordinateConvention",
    "DataQualityReport",
    "Eligibility",
    "EntityType",
    "EstimateType",
    "EvidenceMetadata",
    "FootballEvent",
    "MatchMetadata",
    "MetricEstimate",
    "Normalizer",
    "PlayerState",
    "Point2D",
    "ReceptionConfig",
    "TrackingFrame",
    "TrackingSample",
    "assess_tracking_quality",
    "detect_receptions",
    "distance",
    "point_segment_distance",
    "wrap_angle",
]
