# Detection methods

The camera does not move, so the frisbee can be found by looking for pixels that
change. We built and scored two ways of doing that. Everything after that first
step is shared: the same threshold rule, speck removal, biggest-blob choice,
ellipse fit and scoring. **No method has been chosen yet**: the comparison will be
repeated on new recordings.

## The two methods

### Method A: background subtraction

**A. Background subtraction** (`detect.py`). Learn a picture of the empty scene
from the first second of the clip, then compare every frame with it. The empty
scene is updated slowly (time constant 0.25 s) so that slow changes such as
shadows are absorbed.

Think of a "spot the difference" puzzle. With a photo of the empty room, anything
in a new photo that differs from it must be something new, such as the frisbee.

1. **Learn** a picture of the empty scene: the *background*.
2. **Compare** each new frame with it, pixel by pixel.
3. **Keep** the pixels that differ by more than the camera's noise.
4. **Group** neighbouring "different" pixels into blobs. The biggest blob is taken to be the frisbee.

This works only because the camera does not move. If it did, every pixel would
change.

### Method B: three-frame differencing

**B. Three-frame differencing** (`three_frame.py`). Compare every frame with the
frame `gap` frames before it and the frame `gap` frames after it. Only pixels that
changed in *both* comparisons are kept: that is where the frisbee is now.
(Classic systems such as Collins et al., 2000, use only *past* frames, t-2, t-1
and t, so they do not wait for a later frame; see the pros and cons below.)

```text
gap 1:  frames t-1, t, t+1   (three consecutive frames)
gap 2:  frames t-2, t, t+2
gap 3:  frames t-3, t, t+3
```

## Performance (pilot clips, 5 throws + 1 empty clip per mode)

Recall / precision in %. Targets: recall ≥ 90%, precision ≥ 95%.

| Method | 720p30 | 480p60 | Longest gap at 480p | Delay before a detection |
|---|---|---|---|---|
| A. Background subtraction | 100 / 100 | 90.7 / 94.9 | 101 ms | none |
| B. Three-frame, gap 1 (consecutive) | 97.6 / 100 | **38.2 / 65.0** | 319 ms | 1 frame (33 ms / 17 ms) |
| B. Three-frame, gap 2 | 100 / 100 | 84.3 / 96.1 | 167 ms | 2 frames (67 ms / 33 ms) |
| B. Three-frame, gap 3 | 100 / 100 | 86.8 / 96.7 | 167 ms | 3 frames (100 ms / 50 ms) |
| B. Three-frame, gap 4 | 100 / 100 | 85.3 / 94.1 | 151 ms | 4 frames (133 ms / 67 ms) |

Neither method produced a false alarm in the empty clips, and the median centre
error is 3.4–5.1% of the frisbee's width for both (gap 2 or more).

At 480p the two methods fail on different clips (A vs B with gap 3):

| 480p60 clip | A | B, gap 3 | Main difficulty |
|---|---|---|---|
| side_01 | 83.7 / 100 | 77.6 / 97.4 | Disc passes a dark wall |
| side_02 | 100 / 100 | 100 / 100 | |
| side_03 | 91.8 / 97.8 | 79.6 / 97.5 | |
| tilt_01 | 87.8 / 87.8 | 91.8 / 91.8 | Frisbee's shadow on a white pillar |
| approach_01 | 96.6 / 90.3 | 93.1 / 100 | Small blobs at the image edge |

**Neither method is clearly better on these clips:**

- **720p cannot separate them.** Both found the frisbee in all 85 scored frames.
- **480p, A vs B with gap 3:** A was right and B wrong in 11 frames; B was right and A wrong in 3. A paired test gives p = 0.057, just short of the usual 0.05 for a real difference. B with gap 1 is clearly worse (p < 10⁻²⁶).
- **The comparison is not fully fair to B.** Both use the same threshold rule (1.25 × the noise level), which was designed for A. B compares two noisy frames instead of a smooth background picture, so its threshold comes out about 10% higher and it loses faint frames first. With a lower margin, B catches up (480p, all clips, recall / precision / false alarms in 1,459 frisbee-free frames):

  | Threshold margin | A | B, gap 3 |
  |---|---|---|
  | 1.0 × noise level | 95.6 / 75.0 / 57 | 93.6 / 96.0 / 0 (meets every target) |
  | 1.1 × noise level | 93.6 / 90.1 / 12 | 90.7 / 96.4 / 0 |
  | **1.25 × noise level (used)** | **90.7 / 94.9 / 2** | **86.8 / 96.7 / 0** |

  This sweep was itself done on the same clips, so it shows that the result depends on a setting, not that B is better.
- **Choosing the gap on the scored clips flatters B slightly.** Choosing it on 4 clips and scoring the fifth gives 83.8% recall at 480p instead of 86.8%. Gaps 2, 3 and 4 do not differ significantly.
- **Shape:** A's ellipses fit the hand-marked boxes slightly better at 480p (overlap 0.72 vs 0.67). The centre error is about equal.

## Where three-frame differencing fails, and how the gap fixes it

A frisbee is one plain colour. Where the disc covers the same pixels in two
compared frames, those pixels do not change, so they are not detected:

```text
frame t-1:    ●●●●●●
frame t:        ●●●●●●            moved by 1/3 of its width
changed:      ●●    ●●            only thin crescents; the middle is missing
```

How far the disc moves between the compared frames decides how much of it is seen:

- **30 fps, gap 1:** the disc moves about 0.6 of its width per frame. Most of it lands on new pixels, so it is found (97.6% recall).
- **60 fps, gap 1:** the frames are twice as close in time, so it moves only about 0.3 of its width. Mostly crescents are left, which are missed or misplaced (38.2% recall).
- **60 fps, gap 2–3:** comparing frames further apart increases the movement between the compared frames, and recall recovers to 84–87%.

Measured from the hand marks, B works once the disc moves **at least about half its
own length** between the compared frames: below that, 42% of frames are correct at
480p; above it, 83–89%, with no further gain. For our 27 cm disc that means a gap of
at least 0.135 m ÷ speed (in seconds). Set in seconds, this rule carries over to any
frame rate; set in frames, it does not. A slower throw needs a larger gap, and a disc
that flies straight at the camera, or stops, defeats B. Each extra frame of gap also delays every detection by one frame,
because the method has to wait for frame t+gap.

## Method B's delay

B can only decide on frame t once frame t+gap has arrived, so every answer comes
gap ÷ fps late. A only waits for its own computing. Measured from the hand marks:

| Setting | Delay | Disc flies meanwhile | Straight-line guess over the delay is off by (median) |
|---|---|---|---|
| 480p60, gap 3 | 50 ms | 0.22–0.29 m | about 2 cm |
| 720p30, gap 2 | 67 ms | 0.28–0.35 m | about 3 cm |
| 720p30, gap 3 | 100 ms | 0.42–0.53 m | about 4.6 cm |

- A catching robot must guess ahead anyway, and the delay makes that guess reach
  further. The delay B needs is set by the throw speed, not the frame rate (the disc
  must move about half its length, above), but 60 fps lets it be chosen in 17 ms
  steps instead of 33 ms.
- In each clip's last `gap` frames there is no frame t+gap, so B returns "no frisbee"
  there. This does not affect our scores, because every clip ends after the disc
  has left the image. Live, the same problem appears at the catch: B has not yet
  decided on the newest frames, which show the disc closest to the gripper.
- `evaluate.py` checks *whether* the disc was found in each frame, not *when* the
  answer was ready, so this delay does not show in the scores.
- A past-frames-only version of B (see the cons below) has no delay.

## Pros and cons

| | A. Background subtraction | B. Three-frame differencing |
|---|---|---|
| **Pros** | Sees the whole disc at any speed, even slow or approaching. No delay. One setting (update speed, in seconds, the same at any frame rate). Higher recall at 480p with the margin used. Slightly better ellipse shape. Faster: 6.7 ms per frame at 480p, 16.4 ms at 720p (one processor core). | No picture of the empty scene needed, so people or objects may be in view at the start. Shadows and light changes that do not move are ignored at once. No false alarms at any margin tested, and higher precision at 480p (fewer wrong detections on the pillar-shadow and edge-clutter clips). |
| **Cons** | Needs the first second to be empty to learn the scene. Slow changes take about 0.25 s to be absorbed. A frisbee that hovers in place slowly fades into the background. Sudden changes (lights switched, camera knocked) create false detections until absorbed. | The gap must suit the speed (above): gap 1 fails at 60 fps. As written, every detection waits for a later frame: 50 ms at 60 fps with gap 3, 5–13% of the frisbee's visible flight. A past-frames-only version (frames t, t-gap, t-2·gap) has no wait and scored 83.8% recall at 480p and 100% at 720p in a separate test, a difference from 86.8% that is not significant; it is not in `three_frame.py` yet. A disc that moves slowly, or hovers, shows little or no change. Slower: 12.5 ms per frame at 480p, 29.7 ms at 720p. |
| **Both** | Keep only the biggest blob, so a bigger moving shadow (such as the frisbee's own) can still win. Need the frisbee's colour to differ from what is behind it. | |

## Why we first expected frame differencing to fail

The original plan was three-frame differencing with consecutive frames (gap 1).
Before testing it, we expected it to fail, for these reasons:

1. **The hollow middle.** A plain-coloured disc that overlaps itself between frames leaves its middle unchanged (diagram above).
2. **The centre lagging behind.** In plain *two*-frame differencing, the blob covers the old and the new position, so its centre is half a step behind the frisbee, always in the same direction.
3. **Slow and approaching throws.** A disc flying towards the camera hardly moves in the image, so little changes between frames.
4. **An early simulation** with consecutive frames gave poor results. A later check found this test unfair: it used consecutive frames only, while the standard fix is a larger gap.

What the comparison on real clips showed:

- (1) is real, but only when the disc moves less than about half its length between the compared frames (gap 1 at 60 fps), and a larger gap fixes it.
- (2) applies to two-frame differencing, not to the three-frame version: B's median centre error is as small as A's.
- (3) did not happen on our approach throws (93% recall at 480p with gap 3).
- (4) holds for consecutive frames at 60 fps, but not for consecutive frames at 30 fps, or for a larger gap.

## Other methods considered

| Method | Why it was not used |
|---|---|
| **Colour thresholding** ("find red pixels") | Works only for one frisbee colour, and the red brick wall behind it would also be found. |
| **Hough ellipse detection** (search for ellipse-shaped edges) | It searches over 5 numbers per ellipse (centre x and y, two axes, angle), which is slow. Both methods instead fit an ellipse to the blob's outline with `cv2.fitEllipse`, which is fast. A Hough-style fit may still help later to get a better ellipse *shape* for cut-off or broken blobs. |
| **Ready-made background subtractors** (OpenCV's MOG2, KNN) | The same idea as A with more machinery (see [MOG2](next_steps.md#mog2-a-candidate-for-the-shadow-problem) in the next steps). With its default settings, MOG2 did clearly worse on our clips: 94% recall / 99% precision at 720p and 73% / 32% at 480p. Its shadow marking may still help, so it will be tried at the shadow test. |
| **Deep learning** | Outside the project's scope (classical computer vision only), and would need thousands of labelled images. |

## Why colour and not grey

The red frisbee and the red brick have almost the same *brightness*. In a grey
image the frisbee nearly vanishes. Their *colours* differ, so the detector uses
all three colour channels.
