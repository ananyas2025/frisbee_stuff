# Devil's-advocate review: the "partial" (edge) flag (17 Dec 2026)

**What was reviewed:** `find_frisbee` returns `partial = True` when the blob's bounding box
comes within `EDGE_MARGIN × image width` of any image edge (0.015 → 19 px at 720p, 13 px at 480p).
**Data:** a snapshot of the 10 pilot clips (391 frames: 308 labelled detections, 24 of them with the
hand box touching the edge) and 69 crop images. The raw frames were not available, so nothing
here was re-run on the video. Method: ARS devil's-advocate stance (try to break the feature;
every claim backed by a number or a source).

## Verdicts

| # | Question | Verdict |
|---|---|---|
| 1 | Is 0.015 principled? | **No, it was picked by eye, but it does no harm.** Only 6 cut-off discs have a gap > 0, and 4 of them set the value. On clips it was not tuned on, it catches **75%** (18/24), not 92%. Any value from 1.45% to 1.64% gives the same result. |
| 2 | Why the 2 misses and 8 false flags? | **Mostly label problems, not flag problems.** Both misses are blobs that broke into pieces, with the disc at least ~95% in view. 5 of the 8 "false" flags are discs that really do reach the edge (the hand boxes stop 2–11 px short). Only **1 of 8** flags a disc whose shape was actually good. |
| 3 | Better simple alternatives? | **None of the 5 tested beats the current rule.** Contour fraction ties with it. The ellipse-outside-the-image test, the relative gap, the area ratio and the size jump are all worse. Keep the 4 lines. |
| 4 | Is the centre also wrong? | **Yes. The docstring's "centre is roughly right" is false for deep cut-offs.** The detector finds the centre of the *visible* part as well as the hand box does (median difference 0.04 D). But that centre is shifted inward by (1 − f)/2 × D, where f is the visible fraction: median ≈ 0.16 D, and more than 0.25 D in 8 of 27 edge frames. |
| 5 | Literature | KITTI, PASCAL VOC and MOT16 all label truncation explicitly and leave out or restrict heavily truncated objects. StrongSORT inflates the measurement noise of untrustworthy detections. |
| 6 | Downstream | For a partial detection: **never use its shape**. Use its centre only with a large measurement noise (or only its far edge), and don't let it set the initial velocity. |

## 1. Is 0.015 principled? (sweep and held-out test)

A disc counts as "cut off" when its hand box is within 1 px of the edge (the rule in `evaluate.py`). The vertical margin uses the width, as in the code.

| Margin (% of width) | 0 | 0.5 | 1.0 | 1.5 | 2.0 | 2.5 | 3.0 | 4.0 |
|---|---|---|---|---|---|---|---|---|
| Cut-off caught (of 24) | 18 | 18 | 19 | **22** | 22 | 23 | 24 | 24 |
| Full discs flagged (of 284) | 5 | 6 | 7 | **8** | 11 | 16 | 20 | 27 |

- **Leave-one-clip-out:** pick the margin with the fewest errors (misses + false flags) on 9 clips, then test it on the 10th. The chosen margin was either 0% or 1.45%. Held out: **18/24 caught**, 8/284 flagged (in-sample: 22/24). So the 0.015 is fitted to a handful of examples.
- **Tuning on one resolution and testing on the other:** tuned on 480p and tested on 720p, the margin chosen is 0% and catches 11/13. Tuned on 720p and tested on 480p, it is 2.2%, which catches 10/11 but flags 12/198 full discs. The two modes behave differently. At 720p no full disc came closer than 30 px (2.3%) to an edge, so any margin up to 2.3% costs nothing there. At 480p, full discs pass within 0–14 px of the edges.
- **Width vs height for the vertical margin:** using the height changes one flag at 1.5% (8 → 7 false flags, same 22 caught). **It doesn't matter.**
- **Label noise is the same size as the effect.** If a box within 5 px of the edge counts as cut off, there are 30 cut-offs, and 1.5% catches 26/30 with only 4/278 false flags.

## 2. The misses and false flags, one by one (crops in `edge_snap/crops/`)

**Missed cut-offs (both have the faint tail breaking off into separate specks; only the biggest piece is kept):**
- `480p60_side_01_0183` (gap 25 px): the hand box is 64 px wide, but 45 and 48 px in the frames before and after. The box was stretched over the blur trail to the edge; the disc itself is probably fully in view.
- `720p30_side_03_0098` (gap 28 px): box 94 px vs 99 px in the next frame, so about 95% in view. The faint right part is split into specks. The blob's long axis is 43% shorter than in a nearby frame.
- Both shapes are bad, but the cause is **blob fragmentation**, not the image edge.

**Full discs that were flagged (8):**
- **Labels too short (5):** `480p60_side_01_0234`, `480p60_side_02_0215`, `…0216`, `…0244`, `…0245`. In the difference map (middle panel), the disc or its blur streak clearly reaches the border, while the hand box stops 2–11 px short. **These flags are correct.**
- **Wrong object (1):** `480p60_approach_01_0227`. The biggest blob is clutter at the right edge, 0.4 D from the disc. Flagging it helps.
- **Real false flags (2):**
  - `480p60_tilt_01_0216` (gap 7 px): the mask is fragmented and the shape is bad anyway.
  - `480p60_side_02_0243` (gap 11 px, bottom): a good full ellipse. **This is the only flag that throws away a good shape.**

**Detections with no hand box (13): 11 are flagged.**
- 4 appear to be the real disc entering or leaving but not labelled: `720p30_side_03_0097`, `720p30_tilt_01_0108`, `…0126`, `480p60_side_01_0181`.
- 7 are clutter at the right edge of `480p60_approach_01` (frames 223, 225, 258–264, including 2 false alarms in frisbee-free frames).
- So in practice **"partial" also fires on junk at the edge.** Read it as "near the edge: don't trust", not as "a cut-off disc".

## 3. Simple alternatives, tested (24 cut-off / 284 full)

| Rule | Caught | Full flagged | Notes |
|---|---|---|---|
| **Current: gap ≤ 1.5% of width** | **22** | **8** | |
| (a) fitted ellipse reaches past the border (≥ 0 px) | 17 | 5 | Can't catch blobs that stop short of the edge: their ellipse stays inside the image (6/6 missed) |
| (a′) ellipse within 10 px of the border | 19 | 8 | |
| (b) ≥ 5% of contour points on the border (≤ 1 px) | 18 | 5 | The same as "gap = 0" |
| (b′) ≥ 1% of contour points within the 1.5% band | 22 | 8 | The same as the current rule; stricter fractions lose catches first |
| (c) blob area ÷ ellipse area ≤ 0.85 | 10 | 38 | The two groups overlap: full-disc median 0.97, cut-off median 0.88 |
| (c′) area jumps by ≥ 1.5× from the previous frame | 11 | 52 | Blob area is too noisy from frame to frame |
| (d) gap ÷ blob size ≤ 0.5 | 22 | 19 | ≤ 0.1 gives 18 / 5 |

(b) is **approximate**: the contours were rebuilt from the mask panel of the crops. Lining up each mask with the stored bounding box gave back the stored ellipse exactly in all 69 crops, so the rebuilt contours are reliable.

**Fitting the ellipse with the border points removed** (16 cut-off frames, compared with the nearest clean frame):
- The length/width ratio is better in 14/16 (median error 0.14 → 0.07).
- But the angle is worse in 11/16 (median error 7.7° → 11.1°).
- For comparison, between two clean frames the angle normally changes by a median of 2.4°, and the ratio by 0.04.
- So the shape of a cut-off disc can't be saved this cheaply.

**The bigger picture for orientation:** the shape is "bad" when it differs from a nearby clean frame by more than 0.15 in length/width ratio, 25% in long axis, or 10° in angle. By that test:

| Detections | Bad shape |
|---|---|
| Flagged partial | 76% (16/21) |
| Near the edge (≤ 5% of width) but not flagged | 54% (14/26) |
| Clean, far from the edges | 10% (25/251) |

The flag catches **16 of the 55 bad shapes. 25 of them are far from any edge** (fragmentation, dark wall, blur). Bad shapes don't stop at 1.5%: a 5% margin would catch 30/55, but would also flag 17 good shapes.

## 4. Does the centre go wrong too?

- **What can be measured:** the detector against the hand box. Both see only the visible part.
  - For the 23 flagged detections that touch the edge, the detected centre is a median of **0.04 D** from the box centre (range −0.22 to +0.05 D, along the direction away from the edge). Over all full discs the usual difference is 0.04 D (90% within 0.15 D).
  - So the detector finds the *visible* part as well as the labeller does.
  - Blobs that stop short of the edge are shifted a further +0.14 D inward (`720p30_tilt_01_0109`, `480p60_side_01_0182`).
- **What can't be measured:** the true centre, because the hand box is cut off too. Box-based scoring of these frames would hide the error, since the box centre has the same bias.
- **Geometry:** the centre of the visible part sits (1 − f)/2 × D inside the true centre, where f is the visible fraction. I estimated f from box width ÷ box width in the nearest clean frames. This is rough: 4 frames gave f > 1, because the disc's size changes between frames.
  - For the 27 frames with the box touching the edge, f ranges from 0.21 to 1.0+, median about 0.68. That means a bias of about 0.16 D (≈ 13 px at 720p).
  - **8 of 27 have f < 0.5**, which means a bias of more than 0.25 D: they would *fail* the success criterion if the true centre were known.
  - The catching budget is 0.04 D (`success_definition.md` §4), so even the median bias is 4× too large.

## 5. How datasets and trackers handle cut-off objects (sources checked online, 17 Dec 2026)

- **KITTI** gives every object a `truncated` value from 0 to 1: how much of it leaves the image (format confirmed via the TFDS catalogue and a reproduction of the devkit readme, not the readme itself). Its evaluation levels allow at most 15% truncation (Easy), 30% (Moderate) and 50% (Hard); objects beyond that are left out [1, 2]. Our "ignore frames more than half out of view" rule is the same as KITTI Hard.
- **MOT16** draws the box beyond the image border "to represent the entire person", and records a visibility fraction that includes "image border cropping". The paper doesn't say that visibility changes the scores [3].
- **PASCAL VOC** has a `truncated` flag ("object extends beyond the bounding box"). Vedaldi & Zisserman note that most challenge entrants simply threw truncated examples away, and they model truncation explicitly instead [4, 5].
- **StrongSORT** uses the "NSA Kalman" filter (borrowed from GIAOTracker), R̃ = (1 − c)·R: less trustworthy detections get a larger measurement noise and so less weight [6].
- **Not verified:** a published tracker that down-weights detections *specifically at the image border*. I found none and cite none.

## 6. What the flag should change downstream

- **Orientation:** ignore the ellipse of every partial detection. 76% of them have a bad shape. Of the 5 good ones, 4 were only lightly cut (f ≥ 0.74) and 1 was the full disc `…0243`. The flag can't tell these apart from the bad ones.
- **Tracking:**
  - Keep the centre (the flight is only 17–30 frames, and entry and exit are frames 1–3), but give it a large measurement noise.
  - Or use only the *far edge* of the blob as the measurement, which is not biased by the cut.
  - Don't let partial frames alone set the initial velocity: an inward bias of 0.16–0.35 D on the first frames looks like a wrong speed.
- **Don't drop partial detections outright.** At 60 fps, a disc entering at the edge would lose 2–4 frames at the start of the track.

## Recommendations (ranked)

1. **Use the flag in the tracker as "shape unusable, centre biased inward"** (§6). Expected effect: removes a median inward bias of 0.16 D, up to 0.4 D, from the 24–30 edge frames (about 10% of labelled frames, all at the start or end of a flight). No ellipse with a 30% long-axis error (the flagged median) reaches the orientation step.
2. **Fix the docstring and the label rule.**
   - Docstring: say that the centre of a cut-off disc is shifted inward by (1 − f)/2 × D.
   - In `evaluate.py`, count a hand box within 5 px of the edge as cut off, not 1 px. Effect: 5 of the 8 "false flags" become correct, and the flag scores 26/30 caught with 4/278 false.
   - Add the 4 unlabelled edge frames listed in §2 to the label files.
3. **Leave 0.015 alone, and report it honestly:** chosen on 6 examples, 75% caught on held-out clips, flat from 1.45% to 1.64%. Check it again on the new recording session; don't tune it further on the pilot clips.
4. **Next review target: blob fragmentation**, not the edge. Both misses and 25 of the 55 bad shapes come from a faint part splitting into separate pieces, and only the biggest one is kept. Merging pieces within a few pixels might fix both. **Not tested:** it needs the raw frames.

## Limits of this review

- No raw frames: alternatives that need pixels (merging blobs, a different threshold near the edges, vignetting) were not tested.
- The true centre of a cut-off disc isn't known: the §4 bias comes from geometry, using f estimated from nearby frames (error about ±0.3).
- The "bad shape" reference is the nearest clean frame, 1–4 frames away. Real changes in tilt count as error: 10% of clean frames are "bad" by this test.
- Only 24 cut-off discs from 10 throws in one session; any count here can move by ±2–3 on new data.

## References

1. KITTI object detection benchmark, difficulty definitions. https://www.cvlibs.net/datasets/kitti/eval_object.php
2. KITTI label format (`truncated`, 0–1), via the TensorFlow Datasets catalogue. https://www.tensorflow.org/datasets/catalog/kitti
3. Milan, Leal-Taixé, Reid, Roth, Schindler (2016). MOT16: A Benchmark for Multi-Object Tracking. https://arxiv.org/abs/1603.00831 (Sec. II-B, II-C, III-C)
4. Everingham. PASCAL VOC annotation slides ("Truncated: object extends beyond BB"). https://lear.inrialpes.fr/RecogWorkshop08/documents/everingham.pdf
5. Vedaldi, Zisserman (2009). Structured Output Regression for Detection with Partial Truncation. NeurIPS. https://proceedings.nips.cc/paper_files/paper/2009/file/2a38a4a9316c49e5a833517c45d31070-Paper.pdf
6. Du et al. (2023). StrongSORT: Make DeepSORT Great Again. IEEE Trans. Multimedia. https://arxiv.org/abs/2202.13514 (NSA Kalman, from GIAOTracker, ICCV 2021 workshop)
