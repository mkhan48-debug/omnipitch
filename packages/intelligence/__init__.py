"""Replaceable, deterministic intelligence baselines for OmniPitch.

Every module returns explicit support and provenance.  None of these baselines
is presented as a validated measure of gaze, intent, cognition or causality.
"""

from .belief import BeliefState, EntityBelief, Observation
from .orientation import OrientationEstimate, causal_circular_filter
from .passes import PassCandidate, PassFeasibility, enumerate_ground_passes
from .scan_value import ScanValueEstimate, estimate_discrete_scan_value
from .simulation import AgentState, SimulationConfig, simulate_constant_velocity
from .visibility import Target, VisibilityEstimate, estimate_relative_visibility

__all__ = [
    "AgentState",
    "BeliefState",
    "EntityBelief",
    "Observation",
    "OrientationEstimate",
    "PassCandidate",
    "PassFeasibility",
    "ScanValueEstimate",
    "SimulationConfig",
    "Target",
    "VisibilityEstimate",
    "causal_circular_filter",
    "enumerate_ground_passes",
    "estimate_discrete_scan_value",
    "estimate_relative_visibility",
    "simulate_constant_velocity",
]
