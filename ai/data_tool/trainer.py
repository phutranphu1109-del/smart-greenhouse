# F03 / T05 – train the watering predictor: 6 inputs -> Dense 16 -> Dense 8 -> 4 softmax.
# The LAST day is held out as the test set (time split, not random, so we test on the future).
#   python -m ai.data_tool.trainer ai/data/labeled.csv
import json
import os
import sys

import numpy as np
import pandas as pd

from ai.data_tool.common import FEATURES, LABELS

MODEL_DIR = "ai/models"


def split_last_day(df, days=1):
    # the newest `days` days are the test set (with the public dataset, use 4 so a dry spell is in it)
    cut = df["ts"].max() - 86400 * days
    return df[df["ts"] < cut], df[df["ts"] >= cut]


def confusion(y_true, y_pred, n=len(LABELS)):
    cm = np.zeros((n, n), dtype=int)
    for t, p in zip(y_true, y_pred):
        cm[t, p] += 1
    return cm


def train(df, epochs=60, out_dir=MODEL_DIR, log=print, test_days=1):
    import tensorflow as tf  # imported here so the other tools start fast

    tf.keras.utils.set_random_seed(42)
    train_df, test_df = split_last_day(df, test_days)
    x_train = train_df[FEATURES].to_numpy(np.float32)
    x_test = test_df[FEATURES].to_numpy(np.float32)
    y_train, y_test = train_df["label"].to_numpy(), test_df["label"].to_numpy()

    # Normalise with the TRAINING mean/std; the hub firmware uses the same numbers (model.h).
    mean = x_train.mean(axis=0)
    std = x_train.std(axis=0) + 1e-6
    xn_train, xn_test = (x_train - mean) / std, (x_test - mean) / std

    # Rare classes (overwatered, water now) get a bigger weight so the model doesn't ignore them.
    # sqrt keeps it gentle: full inverse weights made it shout "water now" for every "water soon".
    counts = np.bincount(y_train, minlength=len(LABELS))
    weights = {i: float(np.sqrt(len(y_train) / (len(LABELS) * c))) if c else 0.0
               for i, c in enumerate(counts)}

    model = tf.keras.Sequential([
        tf.keras.Input(shape=(len(FEATURES),)),
        tf.keras.layers.Dense(16, activation="relu"),
        tf.keras.layers.Dense(8, activation="relu"),
        tf.keras.layers.Dense(len(LABELS), activation="softmax"),
    ])
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.fit(xn_train, y_train, epochs=epochs, batch_size=64, validation_split=0.1,
              class_weight=weights, verbose=0)

    y_pred = model.predict(xn_test, verbose=0).argmax(axis=1)
    acc = float((y_pred == y_test).mean())
    cm = confusion(y_test, y_pred)
    log(f"train rows {len(y_train)}, test rows (newest {test_days} day(s)) {len(y_test)}")
    log(f"test accuracy: {acc * 100:.1f} %")
    log("confusion matrix (rows = true, cols = predicted): " + ", ".join(LABELS))
    log(str(cm))

    os.makedirs(out_dir, exist_ok=True)
    model.save(os.path.join(out_dir, "model.keras"))
    np.save(os.path.join(out_dir, "x_train_norm.npy"), xn_train[:2000])  # for int8 calibration
    np.save(os.path.join(out_dir, "x_test_norm.npy"), xn_test)           # for the int8 accuracy check
    np.save(os.path.join(out_dir, "y_test.npy"), y_test)
    meta = {"features": FEATURES, "labels": LABELS, "mean": mean.tolist(), "std": std.tolist(),
            "test_accuracy": acc, "confusion_matrix": cm.tolist(),
            "train_rows": int(len(y_train)), "test_rows": int(len(y_test))}
    with open(os.path.join(out_dir, "model_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    return model, meta


if __name__ == "__main__":
    # python -m ai.data_tool.trainer [labeled.csv] [test_days]
    train(pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "ai/data/labeled.csv"),
          test_days=int(sys.argv[2]) if len(sys.argv) > 2 else 1)
