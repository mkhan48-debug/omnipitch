"""Short-horizon constant-velocity/acceleration counterfactual baseline."""

from __future__ import annotations

import random
from dataclasses import dataclass
from math import hypot


@dataclass(frozen=True, slots=True)
class AgentState:
    entity_id: str
    team_id: str
    x_m: float
    y_m: float
    vx_mps: float
    vy_mps: float
    max_speed_mps: float = 10.0
    active: bool = True


@dataclass(frozen=True, slots=True)
class SimulationConfig:
    horizon_s: float = 2.0
    dt_s: float = 0.1
    rollout_count: int = 64
    acceleration_noise_mps2: float = 0.45
    pitch_length_m: float = 105.0
    pitch_width_m: float = 68.0
    seed: int = 42

    def __post_init__(self) -> None:
        if not 0.5 <= self.horizon_s <= 3.0:
            raise ValueError("baseline horizon must stay within 0.5–3 seconds")
        if not 0.02 <= self.dt_s <= 0.25 or not 1 <= self.rollout_count <= 256:
            raise ValueError("invalid simulation resolution")


@dataclass(frozen=True, slots=True)
class TrajectoryPoint:
    t_s: float
    x_m: float
    y_m: float
    vx_mps: float
    vy_mps: float


@dataclass(frozen=True, slots=True)
class Rollout:
    rollout_index: int
    trajectories: dict[str, tuple[TrajectoryPoint, ...]]
    physical_violation_count: int


@dataclass(frozen=True, slots=True)
class SimulationResult:
    rollouts: tuple[Rollout, ...]
    horizon_s: float
    model_version: str
    seed: int
    estimate_type: str = "simulated"


def simulate_constant_velocity(agents: tuple[AgentState, ...], config: SimulationConfig = SimulationConfig()) -> SimulationResult:
    if len({agent.entity_id for agent in agents}) != len(agents):
        raise ValueError("entity IDs must be unique")
    rollouts: list[Rollout] = []
    steps = round(config.horizon_s / config.dt_s)
    half_length, half_width = config.pitch_length_m / 2, config.pitch_width_m / 2
    for rollout_index in range(config.rollout_count):
        # A derived seed makes each rollout reproducible and comparison-friendly.
        rng = random.Random(config.seed + rollout_index * 104_729)
        state = {agent.entity_id: [agent.x_m, agent.y_m, agent.vx_mps, agent.vy_mps] for agent in agents if agent.active}
        trajectories: dict[str, list[TrajectoryPoint]] = {
            entity_id: [TrajectoryPoint(0.0, values[0], values[1], values[2], values[3])]
            for entity_id, values in state.items()
        }
        violations = 0
        for step in range(1, steps + 1):
            for agent in agents:
                if not agent.active:
                    continue
                values = state[agent.entity_id]
                ax = rng.gauss(0.0, config.acceleration_noise_mps2)
                ay = rng.gauss(0.0, config.acceleration_noise_mps2)
                values[2] += ax * config.dt_s
                values[3] += ay * config.dt_s
                speed = hypot(values[2], values[3])
                if speed > agent.max_speed_mps:
                    scale = agent.max_speed_mps / speed
                    values[2] *= scale
                    values[3] *= scale
                    violations += 1
                values[0] += values[2] * config.dt_s
                values[1] += values[3] * config.dt_s
                if abs(values[0]) > half_length:
                    values[0] = max(-half_length, min(half_length, values[0]))
                    values[2] *= -0.2
                    violations += 1
                if abs(values[1]) > half_width:
                    values[1] = max(-half_width, min(half_width, values[1]))
                    values[3] *= -0.2
                    violations += 1
                trajectories[agent.entity_id].append(TrajectoryPoint(step * config.dt_s, *values))
        rollouts.append(Rollout(rollout_index, {entity_id: tuple(points) for entity_id, points in trajectories.items()}, violations))
    return SimulationResult(tuple(rollouts), config.horizon_s, "constant-velocity-acceleration-0.2", config.seed)
