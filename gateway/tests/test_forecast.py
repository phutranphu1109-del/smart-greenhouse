# F09 / T09 – tests for the moisture trend forecast.
from gateway.ai import forecast as fc

H = 3600


def line(start, slope_per_h, hours=6, step_min=10):
    """Perfect drying curve: start %, losing slope_per_h % every hour."""
    n = int(hours * 60 / step_min) + 1
    return [(i * step_min * 60, start - slope_per_h * i * step_min / 60) for i in range(n)]


def test_drying_pot_gives_hours_to_threshold():
    pts = line(50, 2)                    # ends at 38 % after 6 h, losing 2 %/h
    hours, slope = fc.forecast_hours(pts, 30)
    assert abs(slope + 2) < 1e-6
    assert abs(hours - 4.0) < 1e-6       # (38 - 30) / 2


def test_already_dry_is_zero():
    hours, _ = fc.forecast_hours(line(31, 1), 30)
    assert hours == 0.0


def test_not_drying_gives_none():
    hours, slope = fc.forecast_hours(line(50, 0), 30)
    assert hours is None and abs(slope) < 1e-6


def test_too_little_data():
    assert fc.forecast_hours(line(50, 2)[:3], 30) == (None, None)


def test_watering_jump_resets_the_fit():
    before = line(40, 2, hours=3)                       # dry part
    t0 = before[-1][0] + 600
    after = [(t0 + p[0], p[1]) for p in line(70, 1, hours=3)]  # watered to 70 %, then 1 %/h
    hours, slope = fc.forecast_hours(before + after, 30)
    assert abs(slope + 1) < 1e-6                         # only the part after watering counts
    assert abs(hours - 37) < 1e-6                        # (67 - 30) / 1


def test_detect_events():
    assert fc.detect_events([(0, 40), (600, 55)], pump_was_on=False) == ["manual_watering"]
    assert fc.detect_events([(0, 40), (600, 55)], pump_was_on=True) == []
    assert fc.detect_events([(0, 40), (600, 20)], pump_was_on=False) == ["sensor_fault"]
    assert fc.detect_events([(0, 40)], pump_was_on=False) == []
