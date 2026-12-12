# Clip 4 – How the AI model was made: the data tool (T05)

- **Length:** about 1 min 15 s  ·  **Edit position:** clip 4 of 11
- **Boards:** not needed (laptop only)
- **How:** film without sound first, record the voice-over later (one audio file per shot)
- **Text on screen while editing:** "T05 – Data collection, labelling and training"

## Before filming
- Data tool open in Chrome: **http://localhost:8501** (it is already running).
- In the **left sidebar**, set:
  - **Raw CSV** = `ai/data/combined.csv`
  - **Labeled CSV** = `ai/data/labeled.csv`
- Browser zoom 110–125 % so the text is readable.
- VS Code ready on `ai/data_tool/labeler.py` (only needed for shot 3, optional).

---

## Shot 1 – What it is (≈ 10 s)

**Film:** the data tool's first screen, title and the 4 tabs (Record · Label · Train · Export).

**Voice-over:**
> "To make the AI model we built our own data tool. It has four steps: record, label, train and export."

## Shot 2 – Record: the data (≈ 15 s)

**Film:** tab **1 · Record**. Scroll slowly over the row count, the moisture chart and the table.

**Voice-over:**
> "Here is the data: about forty-nine thousand rows. It mixes a public irrigation dataset from Mendeley,
> our own readings from the real probe, and simulated data. The tool can also record live from our MQTT broker."

## Shot 3 – Label (≈ 15 s)

**Film:** tab **2 · Label**. Show the four rules, press **Run labeler**, then show the label counts.

**Voice-over:**
> "The labeler looks three hours ahead. If the pot drops below thirty percent within three hours, that row is
> 'water soon'. So the model learns to predict, not just copy a threshold."

## Shot 4 – Train (≈ 20 s)

**Film:** tab **3 · Train**. Epochs 60, **Test days 4**, press **Train**. Wait for the result
(cut the waiting out when editing), then point at the **accuracy** and the **confusion matrix**.

**Voice-over:**
> "We train a small neural network: six inputs, two small layers, four outputs. The newest days are kept
> apart for testing. It reaches about eighty-seven percent accuracy, and the table shows where it gets it right
> and wrong."

## Shot 5 – Export (≈ 10 s)

**Film:** tab **4 · Export**, press **Export**, show the model size (about 3.5 KB) and the `model.h` path.

**Voice-over:**
> "Finally the model is shrunk to 8-bit numbers, about three and a half kilobytes, and saved as model.h,
> which goes straight into the hub firmware."

## Shot 6 – Hand-over (≈ 5 s)

**Film:** hold on the export result.

**Voice-over:**
> "Next: how the data gets from the hub to the cloud."

---

**Lecturer must see:** the dataset (rows and chart), the labels, the accuracy and confusion matrix after
training, and the exported `model.h` with its size.

**Note:** pressing Export replaces the model on the laptop. After filming, ask Claude to reflash the hub
(about 1 minute) so the board runs the same model you showed.
