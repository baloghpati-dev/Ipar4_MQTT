import json
import time
import uuid
import threading
import queue

import pytest
import paho.mqtt.client as mqtt

from subscriber import INPUT_TOPIC, OUTPUT_TOPIC


@pytest.fixture
def mqtt_connection():
    ready = threading.Event()
    messages = queue.Queue()
    run_id = uuid.uuid4().hex

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2
    )

    def on_connect(
        client, userdata, flags,
        reason_code, properties
    ):
        if reason_code == 0:
            client.subscribe(OUTPUT_TOPIC, qos=1)

    def on_subscribe(
        client, userdata, mid,
        reason_codes, properties
    ):
        if all(not code.is_failure for code in reason_codes):
            ready.set()

    def on_message(client, userdata, msg):
        data = json.loads(msg.payload)

        if data.get("run_id") == run_id:
            messages.put(data)

    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_message = on_message

    client.connect("127.0.0.1", 1883, 60)
    client.loop_start()

    try:
        assert ready.wait(5), "MQTT kapcsolat sikertelen"

        def send(sequence, temperature=72.0, **changes):
            data = {
                "run_id": run_id,
                "scenario": "overlap",
                "sequence": sequence,
                "timestamp": time.time(),
                "temperature": temperature,
                "true_temperature": temperature,
                "fault": isinstance(temperature, (int, float)) and temperature >= 82
            }

            data.update(changes)

            message = client.publish(
                INPUT_TOPIC,
                json.dumps(data),
                qos=1
            )

            message.wait_for_publish(timeout=5)
            assert message.is_published()

        def receive():
            try:
                return messages.get(timeout=5)
            except queue.Empty:
                pytest.fail("Nem erkezett allapotuzenet")

        yield send, receive, messages

    finally:
        client.disconnect()
        client.loop_stop()


def test_mqtt_normal_state(mqtt_connection):
    send, receive, messages = mqtt_connection

    send(1, 72.0)
    result = receive()

    assert result["sequence"] == 1
    assert result["temperature"] == 72.0
    assert result["fixed_80"] is False
    assert result["ema_hysteresis"] is False


def test_mqtt_overheating(mqtt_connection):
    send, receive, messages = mqtt_connection

    send(1, 90.0)
    result = receive()

    assert result["fixed_80"] is True
    assert result["fixed_78"] is True
    assert result["moving_average"] is True
    assert result["ema_hysteresis"] is True


def test_mqtt_duplicate(mqtt_connection):
    send, receive, messages = mqtt_connection

    send(1)
    receive()

    send(1)

    with pytest.raises(queue.Empty):
        messages.get(timeout=1)

    send(2)

    assert receive()["sequence"] == 2


def test_mqtt_missing_samples(mqtt_connection):
    send, receive, messages = mqtt_connection

    send(1)
    receive()

    send(4)
    result = receive()

    assert result["missing_samples"] == 2


def test_mqtt_invalid_message(mqtt_connection):
    send, receive, messages = mqtt_connection

    send(1, temperature="invalid")

    with pytest.raises(queue.Empty):
        messages.get(timeout=1)

    send(2, temperature=72.0)

    assert receive()["sequence"] == 2


def test_mqtt_latency(mqtt_connection):
    send, receive, messages = mqtt_connection

    send(1)
    result = receive()

    assert result["latency_ms"] >= 0
    assert result["reaction_ms"] >= 0


def test_mqtt_multiple_messages(mqtt_connection):
    send, receive, messages = mqtt_connection

    for sequence in range(1, 21):
        send(sequence)

    results = [receive() for _ in range(20)]

    assert [r["sequence"] for r in results] == list(
        range(1, 21)
    )

    assert results[-1]["missing_samples"] == 0

