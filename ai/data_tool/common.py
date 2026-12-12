# F03 / T05 – feature + label definitions shared by every step of the data tool.
# The hub firmware (firmware/hub/src/feature_builder.cpp) MUST compute the same 6 features
# in the same order, otherwise the model sees garbage.
import numpy as np
import pandas as pd

FEATURES = ["moisture", "moisture_rate", "temperature", "humidity", "light", "minutes_since_watering"]
LABELS = ["ok", "water_soon", "water_now", "overwatered"]   # class index 0..3

RAW_COLUMNS = ["ts", "pot", "moisture", "temperature", "humidity", "light", "pump_on"]

DRY_THRESHOLD = 30.0      # % – below this the pot needs water now
WET_THRESHOLD = 85.0      # % – above this it's overwatered
LOOKAHEAD_MIN = 180       # 3 h look-ahead for "water soon"
RATE_WINDOW_MIN = 30      # moisture change measured over the last 30 min
MAX_MINUTES = 1440        # cap "minutes since watering" at 1 day (also when never watered)


def add_features(raw):
    """raw: rows of RAW_COLUMNS, one per pot per minute. Returns a copy with the 6 features."""
    out = []
    for _, g in raw.sort_values("ts").groupby("pot", sort=False):
        g = g.copy()
        ts = g["ts"].to_numpy(dtype=float)
        m = g["moisture"].to_numpy(dtype=float)
        # moisture_rate (%/h): now minus the reading ~30 min ago. Same rule as the hub's buffer:
        # use the oldest reading inside the window; needs at least 5 min of history.
        idx = np.searchsorted(ts, ts - RATE_WINDOW_MIN * 60, side="left")
        dt_h = (ts - ts[idx]) / 3600.0
        rate = np.where(dt_h >= 5 / 60, (m - m[idx]) / np.where(dt_h > 0, dt_h, 1), 0.0)
        g["moisture_rate"] = rate
        # minutes since the pump last ran for this pot's tray
        last = np.where(g["pump_on"].to_numpy() > 0, ts, np.nan)
        last = pd.Series(last).ffill().to_numpy()
        mins = np.where(np.isnan(last), MAX_MINUTES, (ts - last) / 60.0)
        g["minutes_since_watering"] = np.minimum(mins, MAX_MINUTES)
        out.append(g)
    return pd.concat(out).sort_values(["pot", "ts"]).reset_index(drop=True)
