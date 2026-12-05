#!/usr/bin/env python3
"""Run deterministic scientific contract checks or evaluate a trained baseline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from intelligence.scan_value import estimate_discrete_scan_value
from intelligence.simulation import AgentState, SimulationConfig, simulate_constant_velocity


def contract_checks() -> dict:
    utilities = {"left": [1.0, 0.0], "right": [0.0, 1.0]}
    zero_information = estimate_discrete_scan_value(
        state_probabilities=[0.5, 0.5],
        action_utilities=utilities,
        observation_likelihoods={"uninformative": [1.0, 1.0]},
        sample_count=20_000,
        seed=42,
    )
    perfect_information = estimate_discrete_scan_value(
        state_probabilities=[0.5, 0.5],
        action_utilities=utilities,
        observation_likelihoods={"left": [1.0, 0.0], "right": [0.0, 1.0]},
        sample_count=20_000,
        seed=42,
    )
    config = SimulationConfig(horizon_s=1.0, rollout_count=8, seed=42)
    agents = (AgentState("player", "team", 0, 0, 4, 0),)
    first = simulate_constant_velocity(agents, config)
    second = simulate_constant_velocity(agents, config)
    checks = {
        "zero_information_abs_value_below_0_02": abs(zero_information.mean) < 0.02,
        "perfect_information_near_0_5": abs(perfect_information.mean - 0.5) < 0.02,
        "seeded_simulation_exact_repeat": first == second,
        "short_horizon_enforced": first.horizon_s <= 3.0,
    }
    return {
        "status": "passed" if all(checks.values()) else "failed",
        "checks": checks,
        "estimates": {
            "zero_information": zero_information.mean,
            "perfect_information": perfect_information.mean,
        },
        "warning": "Toy-contract checks validate arithmetic and determinism, not real-match model accuracy.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = contract_checks()
    rendered = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    raise SystemExit(0 if result["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
