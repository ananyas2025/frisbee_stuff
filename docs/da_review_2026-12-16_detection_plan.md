# Devil's advocate review 3: the detection plan (16 Dec 2026)

An independent reviewer built a quick throwaway version of the planned detector
and scored it on all 10 labelled clips against the success definition
([success_definition.md](success_definition.md)). The plan under review was:

> blur, then a background = the median of the first 60 frames, then the colour difference (BGR distance)
> to that background, then threshold 25, remove specks, keep the biggest blob, fit an ellipse.

All numbers below are measured. False-alarm frames are the empty frames outside each
clip's labelled range, ignoring 3 frames next to it.

## Verdict

- **The plan as first written fails.** The wooden door slowly brightens during a clip, and a fixed background turns that into false "frisbees". At 480p: up to 91 false alarms per 100 empty frames, precision as low as 11%.
- **Two one-line changes fix 720p completely:**
  - let the background keep updating slowly (a running average);
  - ignore blobs smaller than about 100 px.

  With these, **all five 720p clips pass**: recall 95–100%, precision 95–100%, **0 false alarms in 517 empty frames**, typical centre error 3–7% of the disc width.
- **480p does not pass at any threshold.** Best: about 85–90% recall with 90–92% precision. The misses are physical: on the dark left wall the disc is almost the same colour as the bricks.
- **"Colour-independent" overstates it; "colour-agnostic" is honest.** The method works for any colour **that differs from what is behind it**. A white disc would vanish against the pillar.

## Measurements

**Improved plan** (updating background, minimum blob size), per clip:

| | 720p30, threshold 22 | 480p60, threshold 18 |
|---|---|---|
| Recall | 95–100% (all clips) | 79–97% |
| Precision | 95–100% | 86–100% |
| False alarms | 0 in 517 empty frames | 0 in 1,452 empty frames |
| Centre error (median) | 3–7% of D | – |
| Longest missed gap | ≤ 1 frame | up to 9 frames (side_01) |

**Threshold sensitivity** (all clips of one resolution together; recall / precision / false alarms per 100 empty frames):

| Threshold | 720p | 480p |
|---|---|---|
| 15 | 90 / 70 / 5.2 | 93 / 60 / 8.3 |
| 18 | 96 / 90 / 1.2 | 90 / 90 / 0.8 |
| 20 | **100 / 96 / 0.8** | 85 / 92 / 0.1 |
| 22 | **99 / 99 / 0** | 81 / 93 / 0 |
| 25 | **98 / 99 / 0** | 75 / 94 / 0 |
| 30 | 91 / 95 / 0 | 65 / 91 / 0 |

Bold = passes the targets. The good range at 720p is narrow (about 20–25), and no
threshold passes at 480p.

**Colour spaces:** plain BGR distance is as good as Lab or noise-normalised distance,
and far better than grey (5–55% of the disc found) or "pure colour" chromaticity (0–17%). Keep BGR.

**Other frisbee colours (simulated):** the share of the flight path where the disc would
be too similar to the background (distance < 25):

| Disc colour | Share too similar |
|---|---|
| White | 4–19% (over the pillar) |
| Grey | 30–56% |
| Black | 33–41% |
| Brick-coloured | 85–89% |
| Our red disc | 0% at 720p, 31–33% at 480p |

## Concerns

**Critical (fixed in the new plan)**
- **C1. The door drift.** A fixed background image goes out of date.
  - Fix: update the background a little every frame (`cv2.accumulateWeighted`, rate 0.05).

  ![Door drift: false blobs at the door edge](images/door_drift.jpg)
  *Left: frames; middle: difference from a fixed background; right: detected pixels. The
  door's edge lights up even before the throw (top row).*
- **C2. No minimum blob size.** Specks of 11–40 px from noise or the door became "detections".
  - Fix: ignore blobs under about 100 px at 720p and 50 px at 480p. Real disc blobs are ≥ 260 px at 720p in 99% of frames.

**Major**
- **M1. Shadows.** In 480p60_tilt_01 (frames 189–193), the disc's shadow on the white pillar is a bigger blob than the disc itself, so the detector picks the shadow.
  - Fix later: a shadow test ("darker, but same colour"), or a learned colour model of the frisbee. For now, report it.

  ![The disc's shadow on the pillar is bigger than the disc](images/pillar_shadow.jpg)
- **M2. 480p on the dark left wall.** Most 480p misses are on the left side and in the first 2–4 frames at the door edge. No threshold can separate a disc that looks almost like the wall. The real fix is **more light** in the next recording session.
- **M3. The ellipse can't yet be trusted for orientation.** Motion blur widens the blob and the threshold eats faint edges. The fitted shape ratio is off by up to 0.2, and the angle varies 9–21°.
  - Report the ellipse, but don't judge it yet: the boxes have no angle to compare with.
  - Flag blobs that touch the image border; their ellipse is meaningless.
- **M4. Tuning on one clip overfits.** Settings tuned on 480p60_side_01 alone did well there but gave up to 22 false alarms per 100 frames on other clips.
  - Fix: choose the threshold on **both** development clips, with the false-alarm target as the limit, then run the other clips once.

**Minor**
- The centre is not noticeably biased by the blur: ellipse centre, blob centre and box centre agree within 1% of D.
- **Speed:** 17.5 ms per 720p frame with OpenCV functions. Fine for now, but tight for real time at 30 fps.
- Frame differencing (comparing frames 2–3 apart) was much worse (recall 23–89%) because the disc shows up twice. Dropped.

## Changes to the plan (accepted)

| # | Function | Change |
|---|---|---|
| E1 | `make_background(frames)` | unchanged: blur, median of the first 60 frames |
| E2 | `update_background(background, frame)` | **new**: slowly blend each new frame into the background |
| E3 | `difference(frame, background)` | unchanged: BGR colour distance |
| E4 | `find_frisbee(diff, threshold, min_area)` | **added**: minimum blob size, and a "touches the border" flag |
| E5 | `evaluate(clip)` | scores per the success definition, plus a per-frame CSV |

Then tune the threshold on both development clips, run the held-out clips once,
and write down the result. Expected: 720p passes and 480p falls short. Only then
add a second cue (learned colour or a shadow test) or tracking.

Before the next recording session: **add light**, and let the disc fly in front of
a background that contrasts with it.
