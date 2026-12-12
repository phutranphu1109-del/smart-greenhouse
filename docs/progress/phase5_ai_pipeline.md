# Phase 5 – TinyML data tool + model (T05, feeds T04)

Status: **done, runs end to end on synthetic data** (2026-11-10). Streamlit app smoke-tested
(label + train buttons, no exceptions). Current `firmware/hub/include/model.h` is trained on
**synthetic** data – retrain on real data before claiming T04 accuracy in the report.

## What's in it (`ai/data_tool/`)

| File | Step | What it does |
| --- | --- | --- |
| `common.py` | – | `FEATURES` (6, fixed order), `LABELS` (4), thresholds, `add_features()` |
| `collector.py` | 1 Record | subscribes `greenhouse/hub/pot/+`, `tele/greenhouse/SENSOR`, `stat/greenhouse/POWER1`; writes one row per pot per minute to CSV |
| `synth_data.py` | 1 (fake) | 7 days × 2 pots × 1/min = 20 160 rows with day/night climate, hot/cloudy days, late and over-generous waterings |
| `labeler.py` | 2 Label | features + look-ahead labels; `relabel()` for manual fixes |
| `trainer.py` | 3 Train | Keras 6→16→8→4, time split (last day = test), sqrt class weights, prints accuracy + confusion matrix, saves `ai/models/` |
| `exporter.py` | 4 Export | int8 TFLite (full integer, representative data) → `ai/models/model_int8.tflite` + `firmware/hub/include/model.h`; re-checks int8 accuracy |
| `app.py` | UI | Streamlit tabs Record / Label / Train / Export (+ "generate synthetic" button) |

## The 6 features (hub must compute exactly these, same order)

| # | Name | How |
| --- | --- | --- |
| 0 | `moisture` | latest %, from the soil node |
| 1 | `moisture_rate` | (now − oldest reading within the last 30 min) / Δt in hours, %/h (negative = drying). 0 if < 5 min of history |
| 2 | `temperature` | °C from Tasmota SHT3X |
| 3 | `humidity` | % from SHT3X |
| 4 | `light` | lux from BH1750 (raw lux; normalisation scales it) |
| 5 | `minutes_since_watering` | minutes since pump (POWER1) last went ON, capped at 1440 (also if never) |

Normalisation `x_norm = (x − FEATURE_MEAN) / FEATURE_STD`, both arrays are in `model.h`.
Then int8: `q = round(x_norm / input_scale) + input_zero_point`, read scale/zero-point from the
input tensor at runtime. Output: argmax of the 4 int8 scores; confidence = `(q − zp) × scale`.

## Labels (look-ahead)

`overwatered` > 85 % · `water_now` < 30 % · `water_soon` if any reading in the next 3 h < 30 % ·
otherwise `ok`. Rows without 3 h of future (end of log) are dropped.

## Results on synthetic data (seed 3)

- 19 800 labeled rows; test = last day (2 882 rows)
- float accuracy **96.9 %**, int8 **96.8 %**, model **3 544 bytes (3.5 KB)**, ~15 µs/row on PC
- confusion (true × pred, ok/soon/now/over): `[[2444,32,0,0],[29,348,0,0],[0,29,0,0],[0,0,0,0]]`
- Over 4 seeds accuracy was 93–97 %. Weak spot: rows just past a threshold (29 % → "soon",
  86 % → "ok"); the test day sometimes has no overwatered rows. Real data will differ – report
  the real numbers.

Tuning history: full inverse class weights made "water soon" all predicted as "water now"
(92 %), so weights are now sqrt; the synthetic generator was changed so every week has all classes.

## How to run

```bash
python -m ai.data_tool.synth_data ai/data/synthetic.csv            # or record real data:
python -m ai.data_tool.collector ai/data/raw.csv                   #   (needs broker + hub/simulator)
python -m ai.data_tool.labeler ai/data/synthetic.csv ai/data/labeled.csv
python -m ai.data_tool.trainer ai/data/labeled.csv
python -m ai.data_tool.exporter                                    # writes firmware/hub/include/model.h
streamlit run ai/data_tool/app.py                                  # same steps with buttons
```

## Git

`ai/data/*` and `ai/models/*` are gitignored (only `ai/data/sample_*.csv` may be committed);
`firmware/hub/include/model.h` **is** committed. Screenshot every tab for report Ch. 3.5.
