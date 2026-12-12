# F03 / T05 – look-ahead labeler: label each row by what ACTUALLY happened in the next 3 h,
# so the model learns to predict, not to copy the 30 % threshold.
#   python -m ai.data_tool.labeler ai/data/raw.csv ai/data/labeled.csv
import sys

import numpy as np
import pandas as pd

from ai.data_tool.common import (DRY_THRESHOLD, LABELS, LOOKAHEAD_MIN, WET_THRESHOLD, add_features)


def label_pot(g):
    """g: one pot, sorted by time, 1 row/min. Returns label index per row (-1 = unknown)."""
    ts = g["ts"].to_numpy(dtype=float)
    m = g["moisture"].to_numpy(dtype=float)
    labels = np.full(len(g), -1)
    end_idx = np.searchsorted(ts, ts + LOOKAHEAD_MIN * 60, side="right")
    for i in range(len(g)):
        if m[i] > WET_THRESHOLD:
            labels[i] = 3                       # overwatered
        elif m[i] < DRY_THRESHOLD:
            labels[i] = 2                       # water now
        elif ts[-1] - ts[i] < LOOKAHEAD_MIN * 60:
            continue                            # not enough future data -> unknown, dropped
        elif m[i + 1:end_idx[i]].min(initial=100) < DRY_THRESHOLD:
            labels[i] = 1                       # will be dry within 3 h -> water soon
        else:
            labels[i] = 0                       # ok for the next 3 h
    return labels


def label(raw):
    """Add features + `label` (int) + `label_name`; rows with unknown label are removed."""
    df = add_features(raw)
    parts = []
    for _, g in df.groupby("pot", sort=False):
        g = g.sort_values("ts").copy()
        g["label"] = label_pot(g)
        parts.append(g)
    df = pd.concat(parts)
    df = df[df["label"] >= 0].copy()
    df["label_name"] = df["label"].map(dict(enumerate(LABELS)))
    return df.sort_values(["pot", "ts"]).reset_index(drop=True)


def relabel(df, pot, ts_from, ts_to, new_label):
    """Manual fix from the app: set every row of `pot` in [ts_from, ts_to] to new_label."""
    mask = (df["pot"] == pot) & (df["ts"] >= ts_from) & (df["ts"] <= ts_to)
    df.loc[mask, "label"] = LABELS.index(new_label)
    df.loc[mask, "label_name"] = new_label
    return int(mask.sum())


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    out = label(pd.read_csv(src))
    out.to_csv(dst, index=False)
    print(f"{len(out)} labeled rows -> {dst}")
    print(out["label_name"].value_counts().to_string())
