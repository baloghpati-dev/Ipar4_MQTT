import json
import csv
from pathlib import Path
from statistics import mean

from simulation import TemperatureSimulator, SCENARIOS
from detectors import (
    FixedThreshold,
    MovingAverage,
    EMAHysteresis
)


SEEDS = [404, 505, 606, 707, 808]
SAMPLES = 1200

OUTPUT = Path("validacio_v2")
OUTPUT.mkdir(exist_ok=True)


def load_algorithms():

    with open(OUTPUT / "best_parameters.json") as file:
        best = json.load(file)

    return {
        "original_80": lambda: FixedThreshold(80),

        "calibrated_fixed": lambda: FixedThreshold(
            **best["fixed"]["parameters"]
        ),

        "moving_average": lambda: MovingAverage(
            **best["moving_average"]["parameters"]
        ),

        "ema_hysteresis": lambda: EMAHysteresis(
            **best["ema_hysteresis"]["parameters"]
        )
    }


def calculate_metrics(tp, tn, fp, fn):

    def divide(a, b):
        return a / b if b else 0

    return {
        "accuracy": divide(tp + tn, tp + tn + fp + fn),
        "precision": divide(tp, tp + fp),
        "recall": divide(tp, tp + fn),
        "f1": divide(2 * tp, 2 * tp + fp + fn),
        "fpr": divide(fp, fp + tn),
        "fnr": divide(fn, fn + tp)
    }


def evaluate(samples, detector):

    tp = tn = fp = fn = 0

    delays = []
    missed_events = 0
    events = 0
    alarm_transitions = 0

    event_start = None
    detected = False
    previous_alarm = False

    details = []

    for sample in samples:

        truth = sample["fault"]

        alarm = detector.update(
            sample["temperature"]
        )

        sequence = sample["sequence"]

        if truth and alarm:
            tp += 1
        elif not truth and not alarm:
            tn += 1
        elif alarm:
            fp += 1
        else:
            fn += 1

        if alarm != previous_alarm:
            alarm_transitions += 1

        previous_alarm = alarm

        if truth:

            if event_start is None:
                event_start = sequence
                detected = False
                events += 1

            if alarm and not detected:
                delays.append(sequence - event_start)
                detected = True

        elif event_start is not None:

            if not detected:
                missed_events += 1

            event_start = None
            detected = False

        details.append({
            **sample,
            "filtered_value": detector.value,
            "alarm": alarm
        })

    if event_start is not None and not detected:
        missed_events += 1

    return {
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        **calculate_metrics(tp, tn, fp, fn),
        "events": events,
        "detected_events": len(delays),
        "missed_events": missed_events,
        "event_detection_rate": (
            len(delays) / events if events else 0
        ),
        "mean_detection_delay": (
            mean(delays) if delays else None
        ),
        "max_detection_delay": (
            max(delays) if delays else None
        ),
        "alarm_transitions": alarm_transitions
    }, details


def save_csv(path, rows):

    with open(path, "w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0])
        )

        writer.writeheader()
        writer.writerows(rows)


def main():

    algorithms = load_algorithms()

    results = []
    all_details = []

    for scenario in SCENARIOS:

        for seed in SEEDS:

            simulator = TemperatureSimulator(
                scenario, seed
            )

            samples = [
                simulator.next_sample()
                for _ in range(SAMPLES)
            ]

            for name, factory in algorithms.items():

                metrics, details = evaluate(
                    samples,
                    factory()
                )

                results.append({
                    "scenario": scenario,
                    "seed": seed,
                    "algorithm": name,
                    "samples": SAMPLES,
                    **metrics
                })

                for row in details:

                    all_details.append({
                        "seed": seed,
                        "algorithm": name,
                        **row
                    })

    save_csv(
        OUTPUT / "validation_results.csv",
        results
    )

    save_csv(
        OUTPUT / "validation_details.csv",
        all_details
    )

    summaries = []

    for scenario in list(SCENARIOS) + ["ALL"]:

        for algorithm in algorithms:

            group = [
                row for row in results
                if row["algorithm"] == algorithm
                and (
                    scenario == "ALL"
                    or row["scenario"] == scenario
                )
            ]

            tp = sum(row["tp"] for row in group)
            tn = sum(row["tn"] for row in group)
            fp = sum(row["fp"] for row in group)
            fn = sum(row["fn"] for row in group)

            events = sum(row["events"] for row in group)

            detected = sum(
                row["detected_events"]
                for row in group
            )

            missed = sum(
                row["missed_events"]
                for row in group
            )

            total_delay = sum(
                (row["mean_detection_delay"] or 0)
                * row["detected_events"]
                for row in group
            )

            maximum_delays = [
                row["max_detection_delay"]
                for row in group
                if row["max_detection_delay"] is not None
            ]

            summaries.append({
                "scenario": scenario,
                "algorithm": algorithm,
                "samples": tp + tn + fp + fn,
                "tp": tp,
                "tn": tn,
                "fp": fp,
                "fn": fn,
                **calculate_metrics(tp, tn, fp, fn),
                "events": events,
                "detected_events": detected,
                "missed_events": missed,
                "event_detection_rate": detected / events,
                "mean_detection_delay": (
                    total_delay / detected
                    if detected else None
                ),
                "max_detection_delay": (
                    max(maximum_delays)
                    if maximum_delays else None
                ),
                "alarm_transitions": sum(
                    row["alarm_transitions"]
                    for row in group
                )
            })

    save_csv(
        OUTPUT / "validation_summary.csv",
        summaries
    )

    print("FUGGETLEN VALIDACIO")
    print("-" * 60)

    print(
        "Egyedi meresi mintak:",
        len(SCENARIOS) * len(SEEDS) * SAMPLES
    )

    print("Algoritmus-kiertekelesek:", len(all_details))

    for row in summaries:

        if row["scenario"] != "ALL":
            continue

        print("\nAlgoritmus:", row["algorithm"])

        for metric in [
            "accuracy",
            "precision",
            "recall",
            "f1",
            "fpr",
            "fnr",
            "event_detection_rate"
        ]:
            print(f"{metric}: {row[metric]:.2%}")

        print("Osszes hibaesemeny:", row["events"])

        print(
            "Fel nem ismert hibaesemenyek:",
            row["missed_events"]
        )

        delay = row["mean_detection_delay"]

        if delay is not None:
            print(
                f"Atlagos felismeresi keses: "
                f"{delay:.2f} minta"
            )
        else:
            print("Felismeresi keses: N/A")

        print(
            "Riasztasi allapotvaltasok:",
            row["alarm_transitions"]
        )

    print("\nEredmenyek mentve: validacio_v2/")


if __name__ == "__main__":
    main()

