import pytest

from detectors import (
    FixedThreshold,
    MovingAverage,
    EMAHysteresis,
    create_detectors
)


def test_fixed_normal():
    detector = FixedThreshold(80)
    assert detector.update(65) is False


def test_fixed_boundary():
    detector = FixedThreshold(80)
    assert detector.update(79.99) is False
    assert detector.update(80) is True
    assert detector.update(80.01) is True


def test_fixed_recovery():
    detector = FixedThreshold(80)
    assert detector.update(85) is True
    assert detector.update(75) is False


def test_moving_average_calculation():
    detector = MovingAverage(77, 3)

    detector.update(70)
    detector.update(75)
    detector.update(80)

    assert detector.value == pytest.approx(75)


def test_moving_average_window():
    detector = MovingAverage(77, 3)

    for value in [70, 75, 80, 85]:
        detector.update(value)

    assert detector.value == pytest.approx(80)
    assert detector.alarm is True


def test_moving_average_spike():
    detector = MovingAverage(77, 5)

    for _ in range(5):
        detector.update(72)

    assert detector.update(90) is False


def test_ema_calculation():
    detector = EMAHysteresis(alpha=0.4)

    detector.update(70)
    detector.update(80)

    assert detector.value == pytest.approx(74)


def test_hysteresis_activation():
    detector = EMAHysteresis(
        alpha=1,
        upper_threshold=78,
        lower_threshold=75
    )

    assert detector.update(77) is False
    assert detector.update(78) is True


def test_hysteresis_alarm_hold():
    detector = EMAHysteresis(
        alpha=1,
        upper_threshold=78,
        lower_threshold=75
    )

    assert detector.update(80) is True
    assert detector.update(77) is True
    assert detector.update(76) is True


def test_hysteresis_recovery():
    detector = EMAHysteresis(
        alpha=1,
        upper_threshold=78,
        lower_threshold=75
    )

    assert detector.update(80) is True
    assert detector.update(75) is False


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf"),
     True, "invalid"]
)
def test_invalid_temperature(value):
    for detector in create_detectors().values():
        with pytest.raises(ValueError):
            detector.update(value)


def test_invalid_window():
    with pytest.raises(ValueError):
        MovingAverage(window=0)


def test_invalid_alpha():
    with pytest.raises(ValueError):
        EMAHysteresis(alpha=0)


def test_invalid_hysteresis_thresholds():
    with pytest.raises(ValueError):
        EMAHysteresis(
            upper_threshold=75,
            lower_threshold=80
        )


def test_independent_detectors():
    first = create_detectors()
    second = create_detectors()

    first["fixed_80"].update(90)

    assert first["fixed_80"].alarm is True
    assert second["fixed_80"].alarm is False

