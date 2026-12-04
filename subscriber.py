import time
import json
import csv
import os
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
PORT = 1883
TOPIC = "ipar4/gep01/homerseklet"
THRESHOLD = 80.0
CSV_FILE = "meresek.csv"

FIELDS = [
    "sequence",
    "timestamp",
    "temperature",
    "true_temperature",
    "fault",
    "alarm",
    "status",
    "latency_ms",
    "reaction_ms"
]

if not os.path.exists(CSV_FILE) or os.path.getsize(CSV_FILE) == 0:
    with open(CSV_FILE, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Sikeres MQTT kapcsolat!", flush=True)
        client.subscribe(TOPIC, qos=1)
    else:
        print(f"Kapcsolati hiba: {reason_code}")

def on_message(client, userdata, msg):
    received = time.time()
    start = time.perf_counter_ns()

    data = json.loads(msg.payload.decode())
    temperature = data["temperature"]

    alarm = temperature >= THRESHOLD
    status = "TULMELEGEDES" if alarm else "NORMAL"

    reaction = (time.perf_counter_ns() - start) / 1000000
    latency = (received - data["timestamp"]) * 1000

    row = {
        "sequence": data["sequence"],
        "timestamp": data["timestamp"],
        "temperature": temperature,
        "true_temperature": data["true_temperature"],
        "fault": data["fault"],
        "alarm": alarm,
        "status": status,
        "latency_ms": round(latency, 4),
        "reaction_ms": round(reaction, 4)
    }

    with open(CSV_FILE, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writerow(row)

    print(
        f"Minta: {data['sequence']} | "
        f"{temperature} C | "
        f"{status} | "
        f"Kesleltetes: {latency:.2f} ms",
        flush=True
    )

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

client.connect(BROKER, PORT, 60)

try:
    client.loop_forever()
except KeyboardInterrupt:
    client.disconnect()
    print("Subscriber leallitva.")
