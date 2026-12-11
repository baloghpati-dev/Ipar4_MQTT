import json
import csv
from pathlib import Path
from itertools import product

from simulation import TemperatureSimulator
from detectors import (
    FixedThreshold,
    MovingAverage,
    EMAHysteresis
)


SEEDS = [101, 202, 303]

SCENARIOS = [
    "overlap",
    "high_noise",
    "sensor_fault"
]

SAMPLES = 1200

OUTPUT = Path("validacio_v2")
OUTPUT.mkdir(exist_ok=True)


def generate_datasets():
    datasets = []

    for scenario in SCENARIOS:
        for seed in SEEDS:

            simulator = TemperatureSimulator(
                scenario, seed
            )

            samples = [
                simulator.next_sample()
                for _ in range(SAMPLES)
            ]

            datasets.append(samples)

    return datasets


def evaluate(factory, datasets):

    tp = tn = fp = fn = 0

    for samples in datasets:

        detector = factory()

        for sample in samples:

            truth = sample["fault"]

            prediction = detector.update(
                sample["temperature"]
            )

            if truth and prediction:
                tp += 1
            elif not truth and not prediction:
                tn += 1
            elif prediction:
                fp += 1
            else:
                fn += 1

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * tp / (2 * tp + fp + fn)
        if 2 * tp + fp + fn else 0
    )

    return {
        "accuracy": (tp + tn) / (tp + tn + fp + fn),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "fpr": fp / (fp + tn),
        "fnr": fn / (fn + tp),
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn
    }


def main():

    datasets = generate_datasets()

    candidates = []

    for threshold in range(74, 83):

        parameters = {
            "threshold": threshold
        }

        metrics = evaluate(
            lambda: FixedThreshold(**parameters),
            datasets
        )

        candidates.append({
            "algorithm": "fixed",
            "parameters": parameters,
            **metrics
        })

    for threshold, window in product(
        range(74, 83),
        [3, 5, 7, 9]
    ):

        parameters = {
            "threshold": threshold,
            "window": window
        }

        metrics = evaluate(
            lambda: MovingAverage(**parameters),
            datasets
        )

        candidates.append({
            "algorithm": "moving_average",
            "parameters": parameters,
            **metrics
        })

    for alpha, upper, gap in product(
        [0.2, 0.3, 0.4, 0.5, 0.6],
        range(76, 83),
        [1, 2, 3, 4]
    ):

        parameters = {
            "alpha": alpha,
            "upper_threshold": upper,
            "lower_threshold": upper - gap
        }

        metrics = evaluate(
            lambda: EMAHysteresis(**parameters),
            datasets
        )

        candidates.append({
            "algorithm": "ema_hysteresis",
            "parameters": parameters,
            **metrics
        })

    best = {}

    for algorithm in [
        "fixed",
        "moving_average",
        "ema_hysteresis"
    ]:

        group = [
            row for row in candidates
            if row["algorithm"] == algorithm
        ]

        winner = max(
            group,
            key=lambda row: (
                row["f1"],
                row["recall"],
                -row["fpr"]
            )
        )

        best[algorithm] = winner

    with open(
        OUTPUT / "calibration_results.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(candidates[0])
        )

        writer.writeheader()

        for row in candidates:

            writer.writerow({
                **row,
                "parameters": json.dumps(
                    row["parameters"]
                )
            })

    with open(
        OUTPUT / "best_parameters.json",
        "w"
    ) as file:

        json.dump(best, file, indent=4)

    print("KALIBRACIO EREDMENYEI")
    print("-" * 50)

    print("Kalibracios mintak:", sum(
        len(dataset) for dataset in datasets
    ))

    print("Vizsgalt konfiguraciok:", len(candidates))

    for algorithm, result in best.items():

        print("\nAlgoritmus:", algorithm)
        print("Parameterek:", result["parameters"])
        print(f"Accuracy: {result['accuracy']:.2%}")
        print(f"Precision: {result['precision']:.2%}")
        print(f"Recall: {result['recall']:.2%}")
        print(f"F1-score: {result['f1']:.2%}")
        print(f"FPR: {result['fpr']:.2%}")
        print(f"FNR: {result['fnr']:.2%}")

    print("\nEredmenyek mentve: validacio_v2/")


if __name__ == "__main__":
    main()

