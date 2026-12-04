import time
import random
import json
import threading
import pandas as pd
import paho.mqtt.client as mqtt
from pathlib import Path

BROKER = "127.0.0.1"
PORT = 1883
TOPIC = "ipar4/gep01/validacio"
SEEDS = [123, 456, 789, 2026]
N = 1200
INTERVAL = 0.01
THRESHOLD = 80.0

Path("validacio").mkdir(exist_ok=True)

records = []
ready = threading.Event()
received = threading.Event()

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        client.subscribe(TOPIC, qos=1)

def on_subscribe(client, userdata, mid, reason_codes, properties):
    if all(not code.is_failure for code in reason_codes):
        ready.set()

def on_message(client, userdata, msg):
    arrival = time.time()
    start = time.perf_counter_ns()

    data = json.loads(msg.payload.decode())
    alarm = data["temperature"] >= THRESHOLD

    reaction = (time.perf_counter_ns() - start) / 1e6

    data["alarm"] = alarm
    data["latency_ms"] = (arrival - data["timestamp"]) * 1000
    data["reaction_ms"] = reaction

    records.append(data)
    received.set()

subscriber = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
subscriber.on_connect = on_connect
subscriber.on_subscribe = on_subscribe
subscriber.on_message = on_message

subscriber.connect(BROKER, PORT, 60)
subscriber.loop_start()

publisher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

try:
    if not ready.wait(10):
        raise RuntimeError("Sikertelen feliratkozas.")

    publisher.connect(BROKER, PORT, 60)
    publisher.loop_start()

    summary = []

    for seed in SEEDS:
        rng = random.Random(seed)
        records.clear()

        print(f"\nTeszt inditasa: seed={seed}", flush=True)

        for sequence in range(1, N + 1):
            fault = (sequence - 1) % 40 >= 30
            reference = 90.0 if fault else 65.0
            temperature = round(reference + rng.gauss(0, 2), 2)

            data = {
                "seed": seed,
                "sequence": sequence,
                "temperature": temperature,
                "true_temperature": reference,
                "fault": fault,
                "timestamp": time.time()
            }

            received.clear()

            info = publisher.publish(
                TOPIC, json.dumps(data), qos=1
            )
            info.wait_for_publish(timeout=5)

            if not received.wait(5):
                raise RuntimeError("Nem erkezett meg a minta.")

            time.sleep(INTERVAL)

        raw = pd.DataFrame(records)
        raw.to_csv(f"validacio/seed_{seed}.csv", index=False)

        duplicates = raw["sequence"].duplicated().sum()
        df = raw.drop_duplicates("sequence").copy()

        expected = set(range(1, N + 1))
        actual = set(df["sequence"])
        missing = len(expected - actual)

        df["noise"] = df["temperature"] - df["true_temperature"]

        fp = (df["alarm"] & ~df["fault"]).sum()
        fn = (~df["alarm"] & df["fault"]).sum()

        normal = (~df["fault"]).sum()
        faulty = df["fault"].sum()

        result = {
            "seed": seed,
            "mintak": len(df),
            "normal_mintak": normal,
            "hibas_mintak": faulty,
            "zaj_atlag_C": df["noise"].mean(),
            "zaj_szoras_C": df["noise"].std(),
            "teves_riasztas": fp,
            "fel_nem_ismert_hiba": fn,
            "pontossag_pct": 100 * (1 - (fp + fn) / len(df)),
            "kesleltetes_atlag_ms": df["latency_ms"].mean(),
            "kesleltetes_p95_ms": df["latency_ms"].quantile(0.95),
            "kesleltetes_max_ms": df["latency_ms"].max(),
            "hianyzo_mintak": missing,
            "ismetlodo_mintak": duplicates
        }

        summary.append(result)

        print(f"Fogadott egyedi mintak: {len(df)}")
        print(f"Teves riasztas: {fp}")
        print(f"Fel nem ismert hiba: {fn}")
        print(f"Pontossag: {result['pontossag_pct']:.2f}%")

    results = pd.DataFrame(summary)
    results.to_csv("validacio/osszesites.csv", index=False)

    print("\nOSSZESITETT EREDMENYEK\n")
    print(results.to_string(index=False))
    print("\nMinden teszt befejezodott.")

finally:
    publisher.disconnect()
    publisher.loop_stop()
    subscriber.disconnect()
    subscriber.loop_stop()
