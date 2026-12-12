# F03 / T05 – the data tool (like data2model): Record -> Label -> Train -> Export, in one page.
# Run from the repo root:  streamlit run ai/data_tool/app.py
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pandas as pd
import streamlit as st

from ai.data_tool import exporter, labeler, synth_data, trainer
from ai.data_tool.collector import Collector
from ai.data_tool.common import FEATURES, LABELS

DATA = "ai/data"
st.set_page_config(page_title="Greenhouse Data Tool", layout="wide")
st.title("🌱 Greenhouse TinyML data tool")
st.caption("Record from MQTT → look-ahead labels → train Keras → export int8 model.h for the hub")

raw_path = st.sidebar.text_input("Raw CSV", f"{DATA}/raw.csv")
labeled_path = st.sidebar.text_input("Labeled CSV", f"{DATA}/labeled.csv")
tab_rec, tab_lab, tab_train, tab_exp = st.tabs(["1 · Record", "2 · Label", "3 · Train", "4 · Export"])

# --- 1. Record --------------------------------------------------------------
with tab_rec:
    st.subheader("Record from the local MQTT broker")
    c1, c2, c3 = st.columns(3)
    host = c1.text_input("Broker", "localhost")
    port = c2.number_input("Port", value=1883)
    period = c3.number_input("Row every (s)", value=60, min_value=1)
    col = st.session_state.get("collector")
    b1, b2, b3 = st.columns(3)
    if b1.button("▶ Start recording", disabled=col is not None):
        st.session_state["collector"] = Collector(raw_path, host, int(port), int(period))
        st.session_state["collector"].start()
        st.rerun()
    if b2.button("■ Stop", disabled=col is None):
        col.stop()
        del st.session_state["collector"]
        st.rerun()
    if b3.button("Generate 7 days of synthetic data"):
        synth_data.simulate(7, 3).to_csv(raw_path, index=False)
        st.success(f"wrote {raw_path}")
    if col:
        st.info(f"Recording… {col.rows_written} rows written (press R to refresh)")
    if os.path.exists(raw_path):
        raw = pd.read_csv(raw_path)
        st.write(f"**{len(raw)} rows** in `{raw_path}`")
        raw["time"] = pd.to_datetime(raw["ts"], unit="s")
        st.line_chart(raw.pivot_table(index="time", columns="pot", values="moisture"))
        st.dataframe(raw.tail(20), width="stretch")

# --- 2. Label -----------------------------------------------------------------
with tab_lab:
    st.subheader("Look-ahead labels")
    st.markdown("- **water now**: moisture < 30 %\n- **water soon**: drops below 30 % within the next 3 h\n"
                "- **ok**: stays above 30 % for 3 h\n- **overwatered**: > 85 %\n\n"
                "Labels come from what happened *later*, so the model predicts instead of copying a threshold.")
    if st.button("Run labeler", disabled=not os.path.exists(raw_path)):
        df = labeler.label(pd.read_csv(raw_path))
        df.to_csv(labeled_path, index=False)
        st.success(f"{len(df)} labeled rows → {labeled_path}")
    if os.path.exists(labeled_path):
        df = pd.read_csv(labeled_path)
        st.bar_chart(df["label_name"].value_counts())
        with st.expander("Manual relabel"):
            r1, r2, r3, r4 = st.columns(4)
            pot = r1.selectbox("Pot", sorted(df["pot"].unique()))
            t0 = r2.text_input("From (YYYY-MM-DD HH:MM)", str(pd.to_datetime(df["ts"].min(), unit="s"))[:16])
            t1 = r3.text_input("To", str(pd.to_datetime(df["ts"].min() + 3600, unit="s"))[:16])
            new = r4.selectbox("New label", LABELS)
            if st.button("Apply relabel"):
                n = labeler.relabel(df, pot, pd.Timestamp(t0).timestamp(), pd.Timestamp(t1).timestamp(), new)
                df.to_csv(labeled_path, index=False)
                st.success(f"{n} rows set to {new}")
        st.dataframe(df[["ts", "pot"] + FEATURES + ["label_name"]].tail(30), width="stretch")

# --- 3. Train -----------------------------------------------------------------
with tab_train:
    st.subheader("Train: 6 → Dense 16 → Dense 8 → 4 softmax (newest days = test set)")
    epochs = st.slider("Epochs", 10, 150, 60)
    # 1 day is fine for our own log; the public dataset needs 4 so a dry spell lands in the test set
    test_days = st.slider("Test days (newest)", 1, 7, 1)
    if st.button("Train", disabled=not os.path.exists(labeled_path)):
        logs = []
        with st.spinner("training…"):
            _, meta = trainer.train(pd.read_csv(labeled_path), epochs=epochs, log=logs.append, test_days=test_days)
        st.session_state["meta"] = meta
        st.code("\n".join(logs))
    meta = st.session_state.get("meta")
    if meta:
        st.metric(f"Test accuracy (held-out last {test_days} day(s))", f"{meta['test_accuracy'] * 100:.1f} %")
        cm = pd.DataFrame(meta["confusion_matrix"], index=[f"true {l}" for l in LABELS],
                          columns=[f"pred {l}" for l in LABELS])
        st.write("Confusion matrix")
        st.dataframe(cm, width="stretch")
        st.write("Normalisation (goes into model.h)")
        st.dataframe(pd.DataFrame({"mean": meta["mean"], "std": meta["std"]}, index=FEATURES))

# --- 4. Export -----------------------------------------------------------------
with tab_exp:
    st.subheader("Export int8 TFLite → firmware/hub/include/model.h")
    if st.button("Export", disabled=not os.path.exists("ai/models/model.keras")):
        logs = []
        with st.spinner("quantising…"):
            tfl, meta = exporter.export(log=logs.append)
        st.code("\n".join(logs))
        st.metric("Model size", f"{len(tfl) / 1024:.1f} KB", help="target < 20 KB")
        st.download_button("Download model_int8.tflite", tfl, "model_int8.tflite")
        with open(exporter.HEADER, encoding="utf-8") as f:
            st.download_button("Download model.h", f.read(), "model.h")
        st.info("Next: `cd firmware/hub && pio run -t upload`. For the OTA story (F08) bump FW_VERSION.")
