import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    normal_temperature: float
    fault_temperature: float
    noise_std: float
    thermal_response: float
    spike_probability: float = 0.0
    spike_amplitude: float = 0.0
    sensor_drift: float = 0.0


SCENARIOS = {
    "baseline": Scenario(65, 90, 2, 1.0),
    "overlap": Scenario(72, 82, 4, 0.3),
    "high_noise": Scenario(72, 82, 6, 0.3),
    "sensor_fault": Scenario(
        72, 82, 4, 0.3,
        spike_probability=0.03,
        spike_amplitude=12,
        sensor_drift=0.003
    )
}


class TemperatureSimulator:

    def __init__(self, scenario="overlap", seed=42):
        if scenario not in SCENARIOS:
            raise ValueError("Ismeretlen szimulacios forgatokonyv")

        self.scenario_name = scenario
        self.config = SCENARIOS[scenario]
        self.rng = random.Random(seed)
        self.sequence = 0
        self.true_temperature = self.config.normal_temperature

    def next_sample(self):
        self.sequence += 1
        config = self.config

        cycle_position = (self.sequence - 1) % 40
        fault = cycle_position >= 30

        target = (
            config.fault_temperature
            if fault
            else config.normal_temperature
        )

        self.true_temperature += (
            target - self.true_temperature
        ) * config.thermal_response

        noise = self.rng.gauss(0, config.noise_std)

        spike = 0.0

        if (
            config.spike_probability > 0
            and self.rng.random() < config.spike_probability
        ):
            spike = self.rng.choice([-1, 1]) * config.spike_amplitude

        drift = config.sensor_drift * self.sequence

        measured_temperature = (
            self.true_temperature
            + noise
            + spike
            + drift
        )

        return {
            "sensor_id": "TEMP_01",
            "sequence": self.sequence,
            "temperature": round(measured_temperature, 2),
            "true_temperature": round(self.true_temperature, 2),
            "target_temperature": target,
            "unit": "C",
            "fault": fault,
            "noise": round(noise, 4),
            "spike": spike,
            "drift": round(drift, 4),
            "scenario": self.scenario_name
        }


