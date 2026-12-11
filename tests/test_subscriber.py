import json
import pytest

from subscriber import MeasurementProcessor


def make_message(sequence=1, **changes):
    data = {
        "run_id": "test-run",
        "scenario": "overlap",
        "sequence": sequence,
        "timestamp": 1000.0,
        "temperature": 72.0,
        "true_temperature": 72.0,
        "fault": False
    }

    data.update(changes)

    return json.dumps(data).encode()


def test_valid_message():
    processor = MeasurementProcessor()

    result = processor.process(
        make_message(),
        received=1000.01
    )

    assert result is not None
    assert result["sequence"] == 1
    assert result["fixed_80"] is False
    assert result["fixed_78"] is False


def test_overheating():
    processor = MeasurementProcessor()

    result = processor.process(
        make_message(temperature=85.0, fault=True),
        received=1000.01
    )

    assert result["fixed_80"] is True
    assert result["fixed_78"] is True
    assert result["moving_average"] is True
    assert result["ema_hysteresis"] is True


def test_latency_calculation():
    processor = MeasurementProcessor()

    result = processor.process(
        make_message(),
        received=1000.025
    )

    assert result["latency_ms"] == pytest.approx(25.0)
    assert result["reaction_ms"] >= 0


def test_duplicate_message():
    processor = MeasurementProcessor()

    processor.process(make_message(), received=1001)

    result = processor.process(
        make_message(),
        received=1001
    )

    assert result is None
    assert processor.duplicates == 1


def test_out_of_order_message():
    processor = MeasurementProcessor()

    processor.process(
        make_message(5),
        received=1001
    )

    result = processor.process(
        make_message(3),
        received=1001
    )

    assert result is None
    assert processor.out_of_order == 1


def test_missing_samples():
    processor = MeasurementProcessor()

    processor.process(
        make_message(1),
        received=1001
    )

    result = processor.process(
        make_message(4),
        received=1001
    )

    assert result["missing_samples"] == 2


def test_invalid_json():
    processor = MeasurementProcessor()

    assert processor.process(
        b"invalid json"
    ) is None

    assert processor.invalid_messages == 1


def test_missing_fields():
    processor = MeasurementProcessor()

    assert processor.process(b"{}") is None
    assert processor.invalid_messages == 1


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), True, "invalid", None]
)
def test_invalid_temperature(value):
    processor = MeasurementProcessor()

    result = processor.process(
        make_message(temperature=value),
        received=1001
    )

    assert result is None
    assert processor.invalid_messages == 1


def test_invalid_sequence():
    processor = MeasurementProcessor()

    result = processor.process(
        make_message(0),
        received=1001
    )

    assert result is None


def test_future_timestamp():
    processor = MeasurementProcessor()

    result = processor.process(
        make_message(timestamp=2000),
        received=1001
    )

    assert result is None


def test_new_run_reset():
    processor = MeasurementProcessor()

    processor.process(
        make_message(1, temperature=90),
        received=1001
    )

    processor.process(
        make_message(5, temperature=90),
        received=1001
    )

    result = processor.process(
        make_message(
            1,
            run_id="new-run",
            temperature=65
        ),
        received=1001
    )

    assert result is not None
    assert result["missing_samples"] == 0
    assert result["ema_hysteresis"] is False


def test_recovery_after_invalid_message():
    processor = MeasurementProcessor()

    processor.process(b"invalid")

    result = processor.process(
        make_message(),
        received=1001
    )

    assert result is not None
    assert processor.invalid_messages == 1

