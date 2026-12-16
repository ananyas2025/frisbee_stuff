# What counts as a successful detection (version 1, 16 Dec 2026)

This document fixes how we measure the frisbee detector **for now**: the 2D
stage, with one camera and colour images only. We chose the numbers ourselves, based on similar
published work and on what catching will eventually need. Section 6 says when
and how to change them.

## 1. The definition in one box

```
D = the frisbee's width in the image (≈ 80 px at 720p, ≈ 60 px at 480p;
    measured from the hand-drawn box in each frame)

A frame counts as:
  CORRECT  the detector reports one frisbee, and its centre is at most
           0.25 × D from the hand-marked centre
           (≈ 20 px ≈ 7 cm at 720p; ≈ 15 px at 480p)
  MISSED   the frisbee is visible, but there is no detection, or it is too far off
  FALSE    a detection in a frame without a frisbee, or too far off
           (a detection that is too far off counts as both missed and false)
  ignored  frames where more than half the frisbee is out of view
```

| Measure | What it means | Target to move on |
|---|---|---|
| **Recall** | Correct ÷ frames where the frisbee is visible | ≥ 90% |
| **Precision** | Correct ÷ all detections | ≥ 95% |
| **False alarms** | False detections in frisbee-free frames | ≤ 1 per 100 frames |
| **Longest gap** | Most frisbee frames missed in a row, mid-flight | ≤ 3 frames at 30 fps |
| **Centre error** | Distance from the hand-marked centre (median, 90th percentile, and the average *direction* of the error) | median ≤ 0.10 × D |
| *Shape (provisional)* | *Overlap (IoU) of the detected and hand-marked box; axis-length error* | *IoU ≥ 0.5, axes within 15%: reported, not yet pass/fail* |

**Fairness rule:** tune the detector on some clips and report these numbers on
*other* clips it was not tuned on.

## 2. Why "within 0.25 × D of the true centre"

Comparable works count a detection as correct when its centre is within a fixed
distance of the hand-marked centre:

| Work | Object | Correct if centre error ≤ |
|---|---|---|
| TrackNet (Huang et al., 2019) | tennis / badminton ball, ~5–8 px | 5 / 7.5 px, about **1 ball width** |
| WASB (Tarashima et al., 2023) | 5 sports-ball datasets | 4 px (also reported for 2–5 px) |
| Table tennis (Kulkarni & Shenoy, 2023) | ball ~30 px | 25 px, about **0.8 ball width** |
| Beach volleyball, classical CV (Gomez et al., 2014) | ball | 20 px |
| Tracking benchmark OTB (Wu et al., 2013) | any object | 20 px (headline score) |

So the usual rule is about **one object width**. We use a quarter of that, for three reasons:

- **The balls in those papers are tiny (5–30 px) and our frisbee is big (~80 px).** One frisbee width is 27 cm, which would accept a detection on the rim. That's useless for catching.
- **0.25 × D is still loose enough to be fair.** It is bigger than the error we can't avoid: our own clicking is off by a few pixels, and motion blur stretches the disc by 13–20 px, so its "true" centre is uncertain by about half of that.
- **A fraction of D works at any resolution or distance.** The same rule applies to 720p and 480p, and when the frisbee is nearer or further away.

We don't use the ellipse-detection benchmarks' rule (overlap > 0.8; Lu et al.).
Motion blur alone pushes the overlap of a perfectly detected disc down to about 0.8: 16 px of blur
on an 80 px disc gives an overlap of about 0.80. So shape is reported, but not yet pass/fail.

## 3. Why these targets

- **Recall ≥ 90%.** The frisbee is visible for only 17–30 frames at 30 fps. Missing 10% still leaves about 15–27 positions to fit a flight path. In the DLR ball-catching robot (Bäuml et al., 2010), vision was the main reason for failed catches, so detection must be reliable.
- **False alarms ≤ 1 per 100 empty frames.** That is about one per clip. A tracker can throw out a single stray detection, but a false alarm that starts a track would make the robot move.
- **Centre error and its direction.** Random errors average out when a flight path is fitted through many frames. A *consistent* error does not. Example: frame differencing tends to place the centre between the old and new disc positions. So we also report the average direction of the error, not just its size.

## 4. How this connects to catching (rough estimate)

These are our own assumptions, not measurements:

- **Grip tolerance:** a gripper can probably catch a 27 cm disc if it is within **±4 cm**. The DLR robot needed < 2 cm, but for a much smaller ball.
- **Error budget:** split that tolerance roughly equally between vision, robot and calibration, and timing. That leaves about **2.3 cm for vision**.
- **Per-frame allowance:** fitting a flight path through 15–30 frames roughly halves or doubles the per-frame error, depending on how far ahead we predict. So each frame may be off by about **1.2 cm ≈ 3.5 px at 720p ≈ 0.04 × D**.

That is **catching grade**, and much stricter than this stage's 0.25 × D. That's on
purpose: first make detection *reliable* (recall, false alarms), then make it
*precise*. Also, distance from the camera can't come from the frisbee's size in
the image accurately enough: blur makes the width uncertain by several pixels.
Depth will have to come from the D455's depth images or a second camera. That is
the later 3D stage.

## 5. How we mark the frisbee (labelling)

- **One drag-box around the frisbee per visible frame.** It gives the centre, the width D and the size for the shape check, all in one action. A single click would give only the centre.
- **Frames without the frisbee need no marking.** We note the first and last visible frame of each clip; everything outside that range is a known-empty frame for counting false alarms.
- **Effort:** about 20–30 boxes per 720p30 clip and 40–50 per 480p60 clip (or every second frame). That is a few hundred in total, not thousands.
- **Measure our own marking accuracy:** mark 30 frames twice. No detector can be judged more precisely than that.
- **Mark by hand, without the detector's suggestions:** pre-filling the boxes would make the detector look better than it is.

## 6. When and how to change this definition

| When | What to change |
|---|---|
| We add depth (3D stage) | Measure the error in cm in 3D instead of pixels (budget in section 4) |
| We add more cameras | Work out each camera's pixel allowance from where the cameras are |
| First catching tests | Set the allowance from real data: which errors still gave a catch |
| Faster throws, longer distances | More blur and bigger jumps: re-check the 0.25 and the gap limit |
| New room or lighting | Re-check the false-alarm target |

**The settings to change** are the factor 0.25, the three targets (90%, 95%,
1 per 100), and the precision target (median ≤ 0.10 × D, moving towards
0.04 × D for catching). We also save a curve of "% of frames correct" for every
factor from 0 to 0.5, so the effect of any change can be read straight off it
without re-running anything. Each change gets a new version of this document,
saying what changed and why.

## 7. Limitations

- **No direct precedent.** We found no peer-reviewed paper on detecting or catching frisbees, so every number is borrowed from ball tracking, clay-disc tracking and general tracking work.
- **Assumptions, not measurements.** The ±4 cm grip tolerance and the error budget are assumptions.
- **Targets are judgement, not yet tested on our data:** 90% recall, 95% precision and 1 false alarm per 100 empty frames.
- **Some details could not be checked in the papers:** which image size TrackNet's and WASB's pixel limits refer to, and how accurate the D455 depth is for a thin, moving disc.

## References

1. Huang, Liao, Chen, İk, Peng (2019). TrackNet: A Deep Learning Network for Tracking High-speed and Tiny Objects in Sports Applications. IEEE AVSS. https://arxiv.org/abs/1907.03698
2. Tarashima, Haq, Wang et al. (2023). Widely Applicable Strong Baseline for Sports Ball Detection and Tracking. BMVC. https://arxiv.org/abs/2311.05237
3. Kulkarni, Shenoy (2023). Table Tennis Stroke Detection and Recognition Using Ball Trajectory Data. arXiv. https://arxiv.org/abs/2302.09657
4. Gomez, Herrera López, Link, Eskofier (2014). Tracking of Ball and Players in Beach Volleyball Videos. PLOS ONE 9(11): e111730. https://doi.org/10.1371/journal.pone.0111730
5. Wu, Lim, Yang (2013). Online Object Tracking: A Benchmark. CVPR. https://openaccess.thecvf.com/content_cvpr_2013/papers/Wu_Online_Object_Tracking_2013_CVPR_paper.pdf
6. Lu, Xia, Shao, Fu. Arc-support Line Segments Revisited: An Efficient High-quality Ellipse Detection. IEEE Trans. Image Processing. https://arxiv.org/abs/1810.03243
7. Bäuml, Wimböck, Hirzinger (2010). Kinematically Optimal Catching a Flying Ball with a Hand-Arm-System. IROS. https://elib.dlr.de/67146/
8. Kim, Shukla, Billard (2014). Catching Objects in Flight. IEEE Trans. Robotics 30(5). https://infoscience.epfl.ch/record/198748
9. Andert, Freudenthal, Levedag (2016). Visual Target Tracking in Clay Pigeon Shooting Sports. VISAPP. https://www.scitepress.org/Papers/2016/56746/56746.pdf
10. Luiten et al. (2020). HOTA: A Higher Order Metric for Evaluating Multi-Object Tracking. IJCV. https://arxiv.org/abs/2009.07736 (multi-object metric; not needed for one frisbee)

Method: literature search following the ARS deep-research steps
(https://github.com/Imbad0202/academic-research-skills): research question,
search, grading the sources, synthesis, limitations.
