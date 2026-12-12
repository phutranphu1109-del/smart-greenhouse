# F03 / T05 – synthetic 7-day log so the whole pipeline runs before real data exists.
# Same columns as the collector writes. Physics: soil dries faster when it's hot, dry and bright;
# a pump run adds ~15 %; sometimes we water late (water_now rows) or too much (overwatered rows).
#   python -m ai.data_tool.synth_data ai/data/synthetic.csv --days 7
import argparse
import math

import numpy as np
import pandas as pd


def climate(minute_of_day, day_type, rng):
    h = minute_of_day / 60
    temp = 26 + 4 * math.sin((h - 9) / 24 * 2 * math.pi) + (3 if day_type == "hot" else 0)
    hum = 72 - 1.6 * (temp - 25) + rng.normal(0, 1)
    light = max(0.0, math.sin((h - 6) / 12 * math.pi)) * (900 if day_type != "cloudy" else 250) if 6 <= h <= 18 else 0
    return temp + rng.normal(0, 0.2), min(max(hum, 25), 95), max(0.0, light + rng.normal(0, 10))


def simulate(days, seed):
    rng = np.random.default_rng(seed)
    start = pd.Timestamp("2026-11-01").timestamp()
    rows = []
    pots = {"A": {"m": 65.0, "base": 1.1}, "B": {"m": 55.0, "base": 1.7}}
    for p in pots.values():
        p["late"] = 0  # minutes we still wait after it went below 30 %
    day_types = rng.choice(["normal", "hot", "cloudy"], size=days, p=[0.5, 0.3, 0.2])
    for minute in range(days * 1440):
        day_type = day_types[minute // 1440]
        temp, hum, light = climate(minute % 1440, day_type, rng)
        for name, p in pots.items():
            rate = p["base"] * (1 + 0.06 * (temp - 25)) * (1 + 0.015 * (60 - hum)) * (1 + light / 1500)
            p["m"] -= max(rate, 0.05) / 60 * rng.uniform(0.8, 1.2)
            pump = 0
            if p["m"] < 30:                     # it's dry: water now, or late (gives "water now" rows)
                if p["late"] == 0:
                    p["late"] = int(rng.choice([1, 30, 90, 180], p=[0.3, 0.3, 0.25, 0.15]))
                p["late"] -= 1
                if p["late"] <= 0:
                    pump = 1
            elif rng.random() < 1 / 4000:       # rare manual top-up by hand
                pump = 1
            if pump:
                # Each watering ends somewhere between "just right" and soggy (> 85 = overwatered),
                # so every week has all 4 classes.
                p["m"] = max(p["m"], float(rng.uniform(55, 96)))
                p["late"] = 0
            p["m"] = float(min(max(p["m"], 8), 97))
            rows.append({"ts": start + minute * 60, "pot": name,
                         "moisture": round(p["m"] + rng.normal(0, 0.4), 2),
                         "temperature": round(temp, 2), "humidity": round(hum, 2),
                         "light": round(light, 1), "pump_on": pump})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default="ai/data/synthetic.csv")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    df = simulate(a.days, a.seed)
    df.to_csv(a.out, index=False)
    print(f"{len(df)} rows -> {a.out}")
