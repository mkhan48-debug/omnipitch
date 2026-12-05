"""Causal last-observed information-state baseline."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from math import exp


@dataclass(frozen=True, slots=True)
class Observation:
    entity_id: str
    t_ms: int
    x_m: float
    y_m: float
    vx_mps: float
    vy_mps: float
    quality: float
    source: str

    def __post_init__(self) -> None:
        if self.t_ms < 0 or not 0 <= self.quality <= 1:
            raise ValueError("invalid observation")


@dataclass(frozen=True, slots=True)
class EntityBelief:
    entity_id: str
    mean_x_m: float
    mean_y_m: float
    mean_vx_mps: float
    mean_vy_mps: float
    variance_x_m2: float
    variance_y_m2: float
    last_observed_ms: int
    last_updated_ms: int
    observation_quality: float
    observation_source: str

    def memory_confidence(self, at_ms: int, tau_s: float) -> float:
        if at_ms < self.last_observed_ms or tau_s <= 0:
            raise ValueError("invalid memory query")
        age_s = (at_ms - self.last_observed_ms) / 1000
        return self.observation_quality * exp(-age_s / tau_s)


@dataclass(frozen=True, slots=True)
class BeliefState:
    at_ms: int
    entities: dict[str, EntityBelief] = field(default_factory=dict)
    process_noise_m2_per_s: float = 0.8
    memory_tau_s: float = 2.5
    model_version: str = "last-observed-cv-0.2"

    def predict_to(self, at_ms: int) -> BeliefState:
        if at_ms < self.at_ms:
            raise ValueError("belief prediction cannot use future-to-past smoothing")
        predicted: dict[str, EntityBelief] = {}
        for entity_id, entity in self.entities.items():
            dt = (at_ms - entity.last_updated_ms) / 1000
            predicted[entity_id] = replace(
                entity,
                mean_x_m=entity.mean_x_m + entity.mean_vx_mps * dt,
                mean_y_m=entity.mean_y_m + entity.mean_vy_mps * dt,
                variance_x_m2=entity.variance_x_m2 + self.process_noise_m2_per_s * dt,
                variance_y_m2=entity.variance_y_m2 + self.process_noise_m2_per_s * dt,
                last_updated_ms=at_ms,
            )
        return replace(self, at_ms=at_ms, entities=predicted)

    def observe(self, observation: Observation, measurement_variance_m2: float = 0.4) -> BeliefState:
        if observation.t_ms < self.at_ms:
            raise ValueError("observations must be applied causally in timestamp order")
        if measurement_variance_m2 <= 0:
            raise ValueError("measurement variance must be positive")
        predicted = self.predict_to(observation.t_ms)
        prior = predicted.entities.get(observation.entity_id)
        if prior is None:
            updated = EntityBelief(
                observation.entity_id,
                observation.x_m,
                observation.y_m,
                observation.vx_mps,
                observation.vy_mps,
                measurement_variance_m2,
                measurement_variance_m2,
                observation.t_ms,
                observation.t_ms,
                observation.quality,
                observation.source,
            )
        else:
            gain_x = prior.variance_x_m2 / (prior.variance_x_m2 + measurement_variance_m2)
            gain_y = prior.variance_y_m2 / (prior.variance_y_m2 + measurement_variance_m2)
            updated = replace(
                prior,
                mean_x_m=prior.mean_x_m + gain_x * (observation.x_m - prior.mean_x_m),
                mean_y_m=prior.mean_y_m + gain_y * (observation.y_m - prior.mean_y_m),
                mean_vx_mps=observation.vx_mps,
                mean_vy_mps=observation.vy_mps,
                variance_x_m2=(1 - gain_x) * prior.variance_x_m2,
                variance_y_m2=(1 - gain_y) * prior.variance_y_m2,
                last_observed_ms=observation.t_ms,
                observation_quality=observation.quality,
                observation_source=observation.source,
            )
        entities = dict(predicted.entities)
        entities[observation.entity_id] = updated
        return replace(predicted, entities=entities)
