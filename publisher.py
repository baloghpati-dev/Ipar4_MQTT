import time
import random
import json
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
PORT = 1883
TOPIC = "ipar4/gep01/homerseklet"

random.seed(42)

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect(BROKER, PORT, 60)
client.loop_start()

sequence = 0

try:
    while True:
        sequence += 1

        fault = (sequence - 1) % 40 >= 30
        true_temperature = 90.0 if fault else 65.0

        temperature = round(
            true_temperature + random.gauss(0, 2), 2
        )

        data = {
            "sensor_id": "TEMP_01",
            "sequence": sequence,
            "temperature": temperature,
            "unit": "C",
            "true_temperature": true_temperature,
            "fault": fault,
            "timestamp": time.time()
        }

        client.publish(
            TOPIC, json.dumps(data), qos=1
        ).wait_for_publish()

        print(f"Elküldve: {data}", flush=True)

        time.sleep(1)

except KeyboardInterrupt:
    print("Szimuláció leállítva.")

finally:
    client.disconnect()
    client.loop_stop()
