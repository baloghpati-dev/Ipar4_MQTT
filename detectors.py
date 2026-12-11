from collections import deque
import math


def validate_temperature(temperature):
    if isinstance(temperature, bool):
        raise ValueError("Ervenytelen homerseklet")

    value = float(temperature)

    if not math.isfinite(value):
        raise ValueError("Ervenytelen homerseklet")

    return value


class FixedThreshold:

    def __init__(self, threshold=80.0):
        self.threshold = threshold
        self.value = None
        self.alarm = False

    def update(self, temperature):
        self.value = validate_temperature(temperature)
        self.alarm = self.value >= self.threshold
        return self.alarm


class MovingAverage:

    def __init__(self, threshold=77.0, window=5):
        if window < 1:
            raise ValueError("Ervenytelen ablakmeret")

        self.threshold = threshold
        self.window = deque(maxlen=window)
        self.value = None
        self.alarm = False

    def update(self, temperature):
        temperature = validate_temperature(temperature)

        self.window.append(temperature)
        self.value = sum(self.window) / len(self.window)

        self.alarm = self.value >= self.threshold

        return self.alarm


class EMAHysteresis:

    def __init__(
        self,
        alpha=0.4,
        upper_threshold=78.0,
        lower_threshold=75.0
    ):
        if not 0 < alpha <= 1:
            raise ValueError("Ervenytelen alfa")

        if lower_threshold >= upper_threshold:
            raise ValueError("Ervenytelen kuszobertékek")

        self.alpha = alpha
        self.upper_threshold = upper_threshold
        self.lower_threshold = lower_threshold

        self.value = None
        self.alarm = False

    def update(self, temperature):
        temperature = validate_temperature(temperature)

        if self.value is None:
            self.value = temperature
        else:
            self.value = (
                self.alpha * temperature
                + (1 - self.alpha) * self.value
            )

        if self.value >= self.upper_threshold:
            self.alarm = True

        elif self.value <= self.lower_threshold:
            self.alarm = False

        return self.alarm


def create_detectors():
    return {
        "fixed_80": FixedThreshold(80.0),
        "fixed_78": FixedThreshold(**{'threshold': 78}),
        "moving_average": MovingAverage(**{'threshold': 77, 'window': 3}),
        "ema_hysteresis": EMAHysteresis(**{'alpha': 0.6, 'upper_threshold': 78, 'lower_threshold': 77})
    }
