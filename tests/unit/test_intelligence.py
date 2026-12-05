from __future__ import annotations

from math import pi

import pytest
from intelligence.belief import BeliefState, Observation
from intelligence.orientation import OrientationObservation, causal_circular_filter
from intelligence.passes import DefenderState, PassCandidate, enumerate_ground_passes
from intelligence.scan_value import estimate_discrete_scan_value
from intelligence.simulation import AgentState, SimulationConfig, simulate_constant_velocity
from intelligence.utility import pass_expected_utility
from intelligence.visibility import Target, estimate_relative_visibility


def test_orientation_is_causal_and_wrap_safe() -> None:
    rows = [
        OrientationObservation(100, pi - 0.05, 1),
        OrientationObservation(200, -pi + 0.05, 1),
        OrientationObservation(400, 0.0, 1),  # future and must be ignored
    ]
    estimate = causal_circular_filter(rows, at_ms=250)
    assert estimate.eligible
    assert abs(abs(estimate.angle_rad or 0) - pi) < 0.1


def test_visibility_is_reproducible_and_uncalibrated() -> None:
    kwargs = dict(observer_xy=(0.0, 0.0), target=Target("t", 10, 0), orientation_rad=0.0, orientation_spread_rad=0.1, samples=128, seed=7)
    first = estimate_relative_visibility(**kwargs)
    second = estimate_relative_visibility(**kwargs)
    assert first == second
    assert first.eligible and not first.calibrated
    assert (first.score or 0) > 0.8


def test_belief_rejects_future_to_past_leakage() -> None:
    belief = BeliefState(0).observe(Observation("x", 100, 1, 2, 1, 0, 0.8, "relative_visibility"))
    predicted = belief.predict_to(1100)
    assert predicted.entities["x"].mean_x_m == pytest.approx(2)
    assert predicted.entities["x"].memory_confidence(1100, 2.5) < 0.8
    with pytest.raises(ValueError):
        predicted.observe(Observation("x", 500, 1, 2, 0, 0, 1, "future"))


def test_pass_baseline_abstains_and_scores_geometry() -> None:
    options = enumerate_ground_passes(
        passer_xy=(0, 0),
        teammates=(PassCandidate("ok", 18, 0), PassCandidate("far", 70, 0)),
        defenders=(DefenderState("d", 9, 5),),
    )
    by_id = {row.receiver_id: row for row in options}
    assert by_id["ok"].eligible and by_id["ok"].score is not None
    assert not by_id["far"].eligible
    assert by_id["far"].score is None


def test_utility_refuses_uncalibrated_probability() -> None:
    estimate = pass_expected_utility(
        completion_probability=0.8,
        success_value=0.1,
        turnover_value=-0.1,
        probability_calibrated=False,
        state_values_validated=True,
    )
    assert not estimate.eligible and estimate.value is None


def test_scan_value_zero_information_and_perfect_information() -> None:
    utilities = {"left": [1.0, 0.0], "right": [0.0, 1.0]}
    zero = estimate_discrete_scan_value(
        state_probabilities=[0.5, 0.5],
        action_utilities=utilities,
        observation_likelihoods={"same": [1.0, 1.0]},
        sample_count=5000,
        seed=3,
    )
    assert abs(zero.mean) < 0.03
    perfect = estimate_discrete_scan_value(
        state_probabilities=[0.5, 0.5],
        action_utilities=utilities,
        observation_likelihoods={"see-left": [1.0, 0.0], "see-right": [0.0, 1.0]},
        sample_count=5000,
        seed=3,
    )
    assert perfect.mean == pytest.approx(0.5, abs=0.03)


def test_simulation_seed_is_reproducible_and_pitch_bounded() -> None:
    agents = (AgentState("p", "a", 52.4, 0, 20, 0, max_speed_mps=8),)
    config = SimulationConfig(horizon_s=1, rollout_count=2, seed=19)
    first = simulate_constant_velocity(agents, config)
    second = simulate_constant_velocity(agents, config)
    assert first == second
    assert all(abs(point.x_m) <= 52.5 for rollout in first.rollouts for point in rollout.trajectories["p"])
