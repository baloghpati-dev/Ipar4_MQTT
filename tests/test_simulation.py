import pytest

from simulation import TemperatureSimulator, SCENARIOS


def test_reproducibility():
    first = TemperatureSimulator("overlap", seed=42)
    second = TemperatureSimulator("overlap", seed=42)

    for _ in range(100):
        assert first.next_sample() == second.next_sample()


def test_different_seeds():
    first = TemperatureSimulator("overlap", seed=42)
    second = TemperatureSimulator("overlap", seed=123)

    assert (
        first.next_sample()["temperature"]
        != second.next_sample()["temperature"]
    )


def test_sequence_numbers():
    simulator = TemperatureSimulator()

    for expected in range(1, 101):
        assert simulator.next_sample()["sequence"] == expected


def test_normal_fault_ratio():
    simulator = TemperatureSimulator()

    samples = [
        simulator.next_sample()
        for _ in range(40)
    ]

    assert sum(sample["fault"] for sample in samples) == 10


def test_gradual_heating():
    simulator = TemperatureSimulator("overlap")

    for _ in range(30):
        simulator.next_sample()

    first = simulator.next_sample()
    second = simulator.next_sample()

    assert first["fault"] is True
    assert 72 < first["true_temperature"] < 82

    assert (
        second["true_temperature"]
        > first["true_temperature"]
    )


def test_gradual_cooling():
    simulator = TemperatureSimulator("overlap")

    for _ in range(39):
        simulator.next_sample()

    last_fault = simulator.next_sample()
    first_normal = simulator.next_sample()

    assert first_normal["fault"] is False

    assert (
        first_normal["true_temperature"]
        < last_fault["true_temperature"]
    )


def test_sensor_drift():
    simulator = TemperatureSimulator("sensor_fault")

    first = simulator.next_sample()

    for _ in range(99):
        last = simulator.next_sample()

    assert last["drift"] > first["drift"]
    assert last["drift"] == pytest.approx(0.3)


def test_sensor_spikes():
    simulator = TemperatureSimulator(
        "sensor_fault",
        seed=42
    )

    samples = [
        simulator.next_sample()
        for _ in range(1000)
    ]

    assert any(sample["spike"] != 0 for sample in samples)


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_sample_structure(scenario):
    simulator = TemperatureSimulator(scenario)
    sample = simulator.next_sample()

    assert sample["scenario"] == scenario
    assert sample["sensor_id"] == "TEMP_01"
    assert sample["unit"] == "C"
    assert isinstance(sample["temperature"], float)
    assert isinstance(sample["fault"], bool)


def test_unknown_scenario():
    with pytest.raises(ValueError):
        TemperatureSimulator("invalid")

