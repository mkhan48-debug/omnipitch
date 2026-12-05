"""Consistent expected-possession utility arithmetic."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class UtilityEstimate:
    value: float | None
    unit: str
    eligible: bool
    reason: str | None
    assumptions: dict[str, float]
    model_version: str = "possession-utility-contract-0.2"


def pass_expected_utility(
    *,
    completion_probability: float | None,
    success_value: float | None,
    turnover_value: float | None,
    action_cost: float = 0.0,
    unit: str = "15s_goal_difference_probability",
    probability_calibrated: bool,
    state_values_validated: bool,
) -> UtilityEstimate:
    if completion_probability is None or success_value is None or turnover_value is None:
        return UtilityEstimate(None, unit, False, "required_model_output_missing", {})
    if not 0 <= completion_probability <= 1:
        raise ValueError("completion probability must be within [0, 1]")
    if not probability_calibrated:
        return UtilityEstimate(None, unit, False, "completion_model_not_calibrated", {})
    if not state_values_validated:
        return UtilityEstimate(None, unit, False, "state_value_model_not_validated", {})
    value = completion_probability * success_value + (1 - completion_probability) * turnover_value - action_cost
    return UtilityEstimate(
        value,
        unit,
        True,
        None,
        {
            "completion_probability": completion_probability,
            "success_value": success_value,
            "turnover_value": turnover_value,
            "action_cost": action_cost,
        },
    )


def model_relative_regret(actual: UtilityEstimate, alternatives: list[UtilityEstimate]) -> UtilityEstimate:
    eligible = [row.value for row in [actual, *alternatives] if row.eligible and row.value is not None and row.unit == actual.unit]
    if not actual.eligible or actual.value is None or len(eligible) != len(alternatives) + 1:
        return UtilityEstimate(None, actual.unit, False, "action_set_contains_unsupported_utility", {})
    return UtilityEstimate(max(eligible) - actual.value, actual.unit, True, None, {})
