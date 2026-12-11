import argparse
import json
import time
import uuid
import threading

import paho.mqtt.client as mqtt

from simulation import TemperatureSimulator, SCENARIOS


BROKER = "127.0.0.1"
PORT = 1883
TOPIC = "ipar4/gep01/homerseklet"


def main():
    parser = argparse.ArgumentParser(
        description="Ipari homerseklet-szimulacio"
    )

    parser.add_argument(
        "--scenario",
        choices=list(SCENARIOS),
        default="overlap"
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--samples", type=int, default=0)

    args = parser.parse_args()

    if args.interval <= 0 or args.samples < 0:
        parser.error("Ervenytelen mintaveteli parameter")

    simulator = TemperatureSimulator(
        args.scenario,
        args.seed
    )

    run_id = uuid.uuid4().hex
    connected = threading.Event()

    def on_connect(
        client, userdata, flags,
        reason_code, properties
    ):
        if reason_code == 0:
            connected.set()

    def on_disconnect(
        client, userdata, flags,
        reason_code, properties
    ):
        connected.clear()

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2
    )

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect

    client.connect(BROKER, PORT, 60)
    client.loop_start()

    try:
        if not connected.wait(timeout=5):
            raise TimeoutError("MQTT kapcsolati hiba")

        print(f"Forgatokonyv: {args.scenario}")
        print(f"Seed: {args.seed}")
        print(f"Mintavetel: {args.interval} s")
        print(f"Futasazonosito: {run_id}")

        count = 0

        while args.samples == 0 or count < args.samples:

            if not connected.wait(timeout=5):
                raise TimeoutError("MQTT kapcsolat megszakadt")

            data = simulator.next_sample()
            data["timestamp"] = time.time()
            data["run_id"] = run_id

            message = client.publish(
                TOPIC,
                json.dumps(data),
                qos=1
            )

            message.wait_for_publish(timeout=5)

            if not message.is_published():
                raise TimeoutError("Sikertelen publikacio")

            count += 1

            print(
                f"Minta: {data['sequence']} | "
                f"Homerseklet: {data['temperature']} C | "
                f"Forgatokonyv: {data['scenario']} | "
                f"Hibaallapot: {data['fault']}",
                flush=True
            )

            if args.samples and count >= args.samples:
                break

            time.sleep(args.interval)

    except KeyboardInterrupt:
        print("Szimulacio leallitva.")

    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()

