#!/usr/bin/env python3
"""Train a transparent pass-completion logistic baseline on match-held-out CSV data."""

from __future__ import annotations

import argparse
import csv
import json
import os
from hashlib import sha256
from math import exp, log
from pathlib import Path
from statistics import mean, pstdev
from tempfile import NamedTemporaryFile

FEATURES = ("distance_m", "lane_clearance_m", "pressure")


def sigmoid(value: float) -> float:
    if value >= 0:
        return 1 / (1 + exp(-value))
    value_exp = exp(value)
    return value_exp / (1 + value_exp)


def load(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    required = {"match_id", "completed", *FEATURES}
    missing = required.difference(rows[0] if rows else {})
    if missing:
        raise SystemExit(f"Training CSV is missing columns: {sorted(missing)}")
    return rows


def fit(rows: list[dict[str, str]], features: tuple[str, ...], iterations: int = 1200, learning_rate: float = 0.04, l2: float = 0.01):
    means = [mean(float(row[name]) for row in rows) for name in features]
    scales = [max(pstdev(float(row[name]) for row in rows), 1e-9) for name in features]
    x = [[1.0, *((float(row[name]) - center) / scale for name, center, scale in zip(features, means, scales, strict=True))] for row in rows]
    y = [int(row["completed"]) for row in rows]
    if set(y) != {0, 1}:
        raise SystemExit("Training partition must contain completed and failed realized passes")
    weights = [0.0] * (len(features) + 1)
    for _ in range(iterations):
        gradient = [0.0] * len(weights)
        for values, label in zip(x, y, strict=True):
            error = sigmoid(sum(weight * value for weight, value in zip(weights, values, strict=True))) - label
            for index, value in enumerate(values):
                gradient[index] += error * value
        for index in range(len(weights)):
            penalty = 0.0 if index == 0 else l2 * weights[index]
            weights[index] -= learning_rate * (gradient[index] / len(rows) + penalty)
    return weights, means, scales


def metrics(rows: list[dict[str, str]], features: tuple[str, ...], weights, means, scales) -> dict[str, float]:
    probabilities, labels = [], []
    for row in rows:
        values = [1.0, *((float(row[name]) - center) / scale for name, center, scale in zip(features, means, scales, strict=True))]
        probabilities.append(sigmoid(sum(weight * value for weight, value in zip(weights, values, strict=True))))
        labels.append(int(row["completed"]))
    eps = 1e-12
    return {
        "brier": sum((probability - label) ** 2 for probability, label in zip(probabilities, labels, strict=True)) / len(rows),
        "log_loss": -sum(label * log(max(eps, probability)) + (1 - label) * log(max(eps, 1 - probability)) for probability, label in zip(probabilities, labels, strict=True)) / len(rows),
        "count": len(rows),
        "positive_rate": sum(labels) / len(labels),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("--test-match-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = load(args.data)
    train_rows = [row for row in rows if row["match_id"] != args.test_match_id]
    test_rows = [row for row in rows if row["match_id"] == args.test_match_id]
    if len(train_rows) < 30 or len(test_rows) < 10:
        raise SystemExit("Need at least 30 training passes and 10 held-out passes; no frame-level random split is allowed")
    weights, centers, scales = fit(train_rows, FEATURES)
    distance_weights, distance_centers, distance_scales = fit(train_rows, ("distance_m",))
    artifact = {
        "schema": "omnipitch-logistic-pass-v1",
        "model_version": "logistic-pass-baseline-0.1",
        "features": FEATURES,
        "weights": weights,
        "centers": centers,
        "scales": scales,
        "training": {
            "row_count": len(train_rows),
            "test_match_id": args.test_match_id,
            "source_sha256": sha256(args.data.read_bytes()).hexdigest(),
            "held_out_metrics": metrics(test_rows, FEATURES, weights, centers, scales),
            "distance_only_baseline": metrics(test_rows, ("distance_m",), distance_weights, distance_centers, distance_scales),
        },
        "limitations": [
            "Only realized passes are labels; unchosen teammates are not treated as failures",
            "Probability output is enabled only in the evaluated feature domain",
            "One held-out match is descriptive and does not establish generalization",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=args.output.parent, delete=False) as temporary:
        json.dump(artifact, temporary, indent=2)
        temporary.write("\n")
        temporary.flush()
        os.fsync(temporary.fileno())
        temp_path = Path(temporary.name)
    os.replace(temp_path, args.output)
    print(json.dumps(artifact["training"], indent=2))


if __name__ == "__main__":
    main()
