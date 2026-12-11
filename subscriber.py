import time
import json
import csv
import math
import os

import paho.mqtt.client as mqtt

from detectors import create_detectors


BROKER = "127.0.0.1"
PORT = 1883

INPUT_TOPIC = "ipar4/gep01/homerseklet"
OUTPUT_TOPIC = "ipar4/gep01/allapot"

CSV_FILE = "meresek_v2.csv"

FIELDS = [
    "run_id",
    "scenario",
    "sequence",
    "timestamp",
    "temperature",
    "true_temperature",
    "fault",
    "fixed_80",
    "fixed_78",
    "moving_average",
    "ema_hysteresis",
    "ma_value",
    "ema_value",
    "latency_ms",
    "reaction_ms",
    "missing_samples"
]


def validate_message(payload):
    data = json.loads(payload)

    if not isinstance(data, dict):
        raise ValueError("Ervenytelen uzenetformatum")

    required = [
        "run_id",
        "scenario",
        "sequence",
        "timestamp",
        "temperature",
        "true_temperature",
        "fault"
    ]

    for field in required:
        if field not in data:
            raise ValueError(f"Hianyzo mezo: {field}")

    for field in ["run_id", "scenario"]:
        if not isinstance(data[field], str) or not data[field]:
            raise ValueError(f"Ervenytelen mezo: {field}")

    if type(data["sequence"]) is not int or data["sequence"] < 1:
        raise ValueError("Ervenytelen sorszam")

    for field in ["temperature", "true_temperature", "timestamp"]:
        if type(data[field]) not in (int, float):
            raise ValueError(f"Ervenytelen szam: {field}")

        if not math.isfinite(data[field]):
            raise ValueError(f"Ervenytelen szam: {field}")

    if data["timestamp"] <= 0:
        raise ValueError("Ervenytelen idobelyeg")

    if type(data["fault"]) is not bool:
        raise ValueError("Ervenytelen hibaallapot")

    return data


class MeasurementProcessor:

    def __init__(self):
        self.run_id = None
        self.last_sequence = 0
        self.missing_samples = 0
        self.duplicates = 0
        self.out_of_order = 0
        self.invalid_messages = 0
        self.detectors = create_detectors()

    def process(self, payload, received=None):

        if received is None:
            received = time.time()

        start = time.perf_counter_ns()

        try:
            data = validate_message(payload)
        except (ValueError, TypeError, OverflowError):
            self.invalid_messages += 1
            return None

        if data["timestamp"] > received:
            self.invalid_messages += 1
            return None

        sequence = data["sequence"]

        if data["run_id"] != self.run_id:
            self.run_id = data["run_id"]
            self.last_sequence = sequence - 1
            self.missing_samples = 0
            self.detectors = create_detectors()

        if sequence == self.last_sequence:
            self.duplicates += 1
            return None

        if sequence < self.last_sequence:
            self.out_of_order += 1
            return None

        if sequence > self.last_sequence + 1:
            self.missing_samples += (
                sequence - self.last_sequence - 1
            )

        self.last_sequence = sequence

        results = {
            name: detector.update(data["temperature"])
            for name, detector in self.detectors.items()
        }

        reaction = (
            time.perf_counter_ns() - start
        ) / 1000000

        latency = (
            received - data["timestamp"]
        ) * 1000

        return {
            "run_id": data["run_id"],
            "scenario": data["scenario"],
            "sequence": sequence,
            "timestamp": data["timestamp"],
            "temperature": data["temperature"],
            "true_temperature": data["true_temperature"],
            "fault": data["fault"],
            **results,
            "ma_value": round(
                self.detectors["moving_average"].value, 4
            ),
            "ema_value": round(
                self.detectors["ema_hysteresis"].value, 4
            ),
            "latency_ms": round(latency, 4),
            "reaction_ms": round(reaction, 4),
            "missing_samples": self.missing_samples
        }


def main():

    processor = MeasurementProcessor()

    if (
        not os.path.exists(CSV_FILE)
        or os.path.getsize(CSV_FILE) == 0
    ):
        with open(CSV_FILE, "w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()

    def on_connect(
        client, userdata, flags,
        reason_code, properties
    ):
        if reason_code == 0:
            print("Sikeres MQTT kapcsolat!", flush=True)
            client.subscribe(INPUT_TOPIC, qos=1)
        else:
            print(f"Kapcsolati hiba: {reason_code}")

    def on_message(client, userdata, msg):

        received = time.time()

        result = processor.process(
            msg.payload,
            received
        )

        if result is None:
            print(
                "Elutasitott uzenet | "
                f"Hibas: {processor.invalid_messages} | "
                f"Duplikalt: {processor.duplicates} | "
                f"Sorrendhiba: {processor.out_of_order}",
                flush=True
            )
            return

        with open(CSV_FILE, "a", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=FIELDS
            )
            writer.writerow(result)

        message = client.publish(
            OUTPUT_TOPIC,
            json.dumps(result),
            qos=1
        )

        if message.rc != mqtt.MQTT_ERR_SUCCESS:
            print(
                f"Allapotuzenet kuldesi hiba: {message.rc}",
                flush=True
            )

        print(
            f"Minta: {result['sequence']} | "
            f"T: {result['temperature']:.2f} C | "
            f"FIX80: {int(result['fixed_80'])} | "
            f"FIX78: {int(result['fixed_78'])} | "
            f"MA: {int(result['moving_average'])} | "
            f"EMA: {int(result['ema_hysteresis'])} | "
            f"Kesleltetes: {result['latency_ms']:.2f} ms",
            flush=True
        )

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2
    )

    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(BROKER, PORT, 60)

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("Subscriber leallitva.")
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()

