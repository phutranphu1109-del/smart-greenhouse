# F09 / T09 – AI on the gateway: forecast hours until each pot needs water + detect events.
# Method: least-squares line through the last 6 h of moisture (numpy.polyfit),
# then solve for when the line hits the 30 % threshold.
import numpy as np

MIN_POINTS = 6          # need a few readings before a fit means anything
MIN_SPAN_H = 0.5        # ... spread over at least 30 min
WATERING_JUMP = 5.0     # % rise between two readings = someone/something watered


def since_last_watering(points):
    """Only fit the part after the last watering, otherwise the jump ruins the slope."""
    start = 0
    for i in range(1, len(points)):
        if points[i][1] - points[i - 1][1] > WATERING_JUMP:
            start = i
    return points[start:]


def forecast_hours(points, threshold=30.0):
    """points = [(unix_ts, moisture), ...] oldest first.

    Returns (hours_until_threshold, slope_percent_per_hour).
    hours is 0 if already below, None if not enough data or the soil isn't drying.
    """
    points = since_last_watering(points)
    if len(points) < MIN_POINTS:
        return None, None
    t = np.array([p[0] for p in points], dtype=float)
    m = np.array([p[1] for p in points], dtype=float)
    hours = (t - t[-1]) / 3600.0               # 0 = now, negative = past
    if hours[-1] - hours[0] < MIN_SPAN_H:
        return None, None
    slope, now_value = np.polyfit(hours, m, 1)  # m ≈ slope * h + now_value
    slope = float(slope)
    if now_value <= threshold:
        return 0.0, slope
    if slope >= -0.05:                          # flat or getting wetter: no forecast
        return None, slope
    return float((threshold - now_value) / slope), slope


def detect_events(points, pump_was_on):
    """Simple event rules on the last readings; returned as text for CoreIOT + the event log.

    - manual_watering: moisture jumped but our pump didn't run (someone watered by hand)
    - sensor_fault:    moisture dropped > 15 % between two readings (probe pulled out / bad wire)
    """
    events = []
    if len(points) >= 2:
        diff = points[-1][1] - points[-2][1]
        if diff > WATERING_JUMP and not pump_was_on:
            events.append("manual_watering")
        if diff < -15:
            events.append("sensor_fault")
    return events
