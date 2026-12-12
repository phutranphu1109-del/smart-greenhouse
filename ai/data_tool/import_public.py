# F03 / T05 – import a public dataset into our raw format (ts, pot, moisture, temperature, humidity, light, pump_on)
# so the normal labeler -> trainer -> exporter steps can use it. We only had the borrowed boards for one day,
# so 20 days of someone else's real sensor log stands in for the 5-7 days of our own logging.
#
# Dataset: Howlader & Priyanka (2026), "Environmental Sensor Dataset for LSTM-Based Predictive Irrigation
# in Smart Home Gardening Using Edge IoT", Mendeley Data V1, doi:10.17632/jtsyb593fy.1, licence CC BY 4.0.
# 960 rows, every 30 min for 20 days: Temperature_C, Humidity_pct, Soil_Moisture_pct, Light_Intensity, Pump_Status.
#
# Usage: python -m ai.data_tool.import_public <file.xlsx> ai/data/public_mendeley.csv [--after ai/data/synthetic.csv]
import argparse

import numpy as np
import pandas as pd

from ai.data_tool.common import RAW_COLUMNS

# Their probe reads ~85 % right after watering and ~55 % on a normal day before watering.
# Our calibration puts "freshly watered" at ~80 % and "needs water" at ~35 %, so map 85 -> 80 and 55 -> 35.
# Without this every row would sit above our 30 % dry line and the model would never see "water now".
SRC_WET, DST_WET = 85.0, 80.0
SRC_DRY, DST_DRY = 55.0, 35.0
SCALE = (DST_WET - DST_DRY) / (SRC_WET - SRC_DRY)


def rescale_moisture(m):
    return np.clip(DST_DRY + (m - SRC_DRY) * SCALE, 0, 100)


def load(path, pot="M"):
    d = pd.read_excel(path)
    # seconds since 1970, independent of the datetime unit pandas picks
    ts = (pd.to_datetime(d["Timestamp"]) - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)
    raw = pd.DataFrame({
        "ts": ts.astype(float),
        "pot": pot,
        "moisture": rescale_moisture(d["Soil_Moisture_pct"].astype(float)),
        "temperature": d["Temperature_C"].astype(float),
        "humidity": d["Humidity_pct"].astype(float),
        "light": d["Light_Intensity"].astype(float),   # 0..949, close enough to our lux scale
        "pump_on": d["Pump_Status"].astype(int),
    })
    return to_one_minute(raw)


def to_one_minute(raw):
    """Our pipeline expects one row per minute (like the collector). Interpolate the 30-min samples;
    the pump flag stays only on the minute it was logged, it marks a watering, not a duration."""
    raw = raw.set_index("ts")
    grid = np.arange(raw.index.min(), raw.index.max() + 1, 60.0)
    num = raw[["moisture", "temperature", "humidity", "light"]].reindex(raw.index.union(grid)).interpolate("index")
    out = num.loc[grid].copy()
    out["pump_on"] = raw["pump_on"].reindex(grid).fillna(0).astype(int).to_numpy()
    out["pot"] = raw["pot"].iloc[0]
    out = out.reset_index().rename(columns={"index": "ts"})
    return out[RAW_COLUMNS]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--after", help="shift timestamps to start right after this CSV ends, so the trainer's "
                                    "'last day = test set' split tests on the public data")
    a = ap.parse_args()
    df = load(a.src)
    if a.after:
        start = pd.read_csv(a.after, usecols=["ts"])["ts"].max() + 60
        df["ts"] += start - df["ts"].min()
    df.to_csv(a.dst, index=False)
    print(f"{len(df)} one-minute rows -> {a.dst}; moisture {df.moisture.min():.1f}..{df.moisture.max():.1f} %, "
          f"{int(df.pump_on.sum())} waterings")
