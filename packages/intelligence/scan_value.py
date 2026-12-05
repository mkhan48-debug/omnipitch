"""Tractable discrete expected-value-of-information baseline."""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import sqrt


@dataclass(frozen=True, slots=True)
class ScanValueEstimate:
    mean: float
    monte_carlo_standard_error: float
    interval_95: tuple[float, float]
    prior_best_action: str
    no_clear_advantage: bool
    sample_count: int
    seed: int
    model_version: str = "discrete-information-value-0.2"


def _normalize(values: Sequence[float]) -> list[float]:
    if any(value < 0 for value in values):
        raise ValueError("probabilities cannot be negative")
    total = sum(values)
    if total <= 0:
        raise ValueError("probabilities must have positive mass")
    return [value / total for value in values]


def _sample_index(rng: random.Random, probabilities: Sequence[float]) -> int:
    draw = rng.random()
    cumulative = 0.0
    for index, probability in enumerate(probabilities):
        cumulative += probability
        if draw <= cumulative:
            return index
    return len(probabilities) - 1


def estimate_discrete_scan_value(
    *,
    state_probabilities: Sequence[float],
    action_utilities: Mapping[str, Sequence[float]],
    observation_likelihoods: Mapping[str, Sequence[float]],
    scan_cost: float = 0.0,
    sample_count: int = 20_000,
    seed: int = 42,
) -> ScanValueEstimate:
    """Estimate value of a noisy observation without exposing latent truth to policy.

    Actions are selected from exact posteriors; independent latent-state draws
    evaluate their outcomes.  This avoids selecting and evaluating on the same
    noisy action-value estimates while keeping a seeded Monte Carlo error term.
    """

    if sample_count < 100:
        raise ValueError("sample_count must be at least 100")
    prior = _normalize(state_probabilities)
    state_count = len(prior)
    if not action_utilities or not observation_likelihoods:
        raise ValueError("actions and observations are required")
    if any(len(values) != state_count for values in action_utilities.values()):
        raise ValueError("each action needs one utility per latent state")
    if any(len(values) != state_count for values in observation_likelihoods.values()):
        raise ValueError("each observation needs one likelihood per latent state")
    for state_index in range(state_count):
        total = sum(likelihood[state_index] for likelihood in observation_likelihoods.values())
        if abs(total - 1.0) > 1e-8:
            raise ValueError("observation likelihoods must sum to one for every state")

    prior_values = {action: sum(p * u for p, u in zip(prior, utilities, strict=True)) for action, utilities in action_utilities.items()}
    prior_action = max(prior_values, key=prior_values.get)  # type: ignore[arg-type]
    prior_best = prior_values[prior_action]
    observations = list(observation_likelihoods)
    policy_by_observation: dict[str, str] = {}
    for observation in observations:
        posterior = _normalize([prior[index] * observation_likelihoods[observation][index] for index in range(state_count)])
        values = {action: sum(p * u for p, u in zip(posterior, utilities, strict=True)) for action, utilities in action_utilities.items()}
        policy_by_observation[observation] = max(values, key=values.get)  # type: ignore[arg-type]

    rng = random.Random(seed)
    increments: list[float] = []
    for _ in range(sample_count):
        state = _sample_index(rng, prior)
        likelihoods = [observation_likelihoods[name][state] for name in observations]
        observation = observations[_sample_index(rng, likelihoods)]
        chosen = policy_by_observation[observation]
        increments.append(action_utilities[chosen][state] - prior_best - scan_cost)
    mean = sum(increments) / sample_count
    variance = sum((value - mean) ** 2 for value in increments) / (sample_count - 1)
    standard_error = sqrt(variance / sample_count)
    interval = (mean - 1.96 * standard_error, mean + 1.96 * standard_error)
    return ScanValueEstimate(mean, standard_error, interval, prior_action, interval[0] <= 0 <= interval[1], sample_count, seed)
