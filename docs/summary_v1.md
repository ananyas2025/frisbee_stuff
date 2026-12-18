# Frisbee detector, version 1: summary (17 Dec 2026)

## What it does

The detector finds a flying frisbee in video from one Intel RealSense D455 camera,
using classical computer vision (no deep learning). For every frame it reports the
frisbee's centre and an ellipse fitted to its outline. The ellipse is the starting point for
estimating the disc's tilt later.

## How it works

1. **Learn the empty scene** from the first second of the clip: the per-pixel median of slightly blurred frames.
2. **Measure the camera noise** in those frames, and set the detection threshold to 1.25 × the noise level. The threshold adjusts itself to the room and camera settings.
3. **For every later frame:**
   - mark pixels whose colour differs from the empty scene by more than the threshold;
   - remove specks;
   - take the biggest blob, ignoring blobs below 0.01% of the image;
   - fit an ellipse.
4. **Keep updating the empty scene** (time constant 0.25 s), so shadows and slow lighting changes are absorbed. This is the standard "background maintenance" step of background subtraction.

The method doesn't assume the frisbee's colour. It works for any disc that looks
different from what's behind it.

**A second method was compared:** three-frame differencing (each frame compared
with the frames `gap` frames before and after it; `three_frame.py`). Scored the same
way, recall / precision in %:

| | 720p30 | 480p60 |
|---|---|---|
| Background subtraction (above) | 100 / 100 | 90.7 / 94.9 |
| Three-frame, consecutive frames (gap 1) | 97.6 / 100 | 38.2 / 65.0 |
| Three-frame, gap 3 | 100 / 100 | 86.8 / 96.7, but each detection is delayed by 3 frames (50 ms) |

With consecutive frames at 60 fps, the plain-coloured disc overlaps itself between
frames and only thin crescents change; a larger gap recovers this. On these clips the
two methods cannot be told apart (paired test p = 0.057 at 480p, and B improves with
a lower threshold margin). No method has been chosen yet; see [detection_methods.md](detection_methods.md) for pros and cons.

## How it was tested

- **Data:** 10 pilot throws in a dim lab, 5 at 1280×720 / 30 fps and 5 at 848×480 / 60 fps (exposure 10 ms to cancel light flicker, gain 96). The frisbee centre was marked by hand in about 320 frames.
- **Success definition** (chosen from comparable ball-tracking work; [details](success_definition.md)): a detection is correct if its centre is within **a quarter of the frisbee's width** (about 7 cm) of the hand mark.
- **Targets:**
  - recall ≥ 90%;
  - precision ≥ 95%;
  - ≤ 1 false alarm per 100 frisbee-free frames;
  - median centre error ≤ 10% of the width;
  - no gap longer than 100 ms.

## Results

| | Recall | Precision | False alarms | Median centre error | Longest gap | |
|---|---|---|---|---|---|---|
| **720p30** | **100%** (95.7–100) | **100%** (95.7–100) | 0 / 100 | 5.1% of width | 0 ms | **PASS** |
| **480p60** | 90.7% (85.9–94.0) | 94.9% (90.8–97.2) | 0.1 / 100 | 3.5% of width | 101 ms | borderline |

Brackets: 95% confidence ranges.

![Detections: red = detector, green = hand mark](images/detections.jpg)

*Red ellipse: detector. Green box: hand mark. The first three are correct; the last is the main failure:
the frisbee's shadow on the white pillar is picked instead of the frisbee.*

## What we learned

- **Grey-level motion detection, the original plan, doesn't work here:** the red disc is as bright as the brick wall, so only 10–40% of it was found. Comparing **colour** instead finds the whole disc.
- **A fixed background fails:** a person's shadow moving across a door caused up to 80 false alarms per 100 frames. A slowly updating background fixed this completely.
- **The difference between 720p and 480p comes from the throws,** not the camera mode:
  - three 480p throws were further away, faster, and crossed a dark wall and the pillar;
  - shrinking 720p frames to 480p size gives the same results, and so does cutting 480p to 30 fps.
- **Lost frames:** under 1% of frames were lost in recording, and the timestamps account for them.

## Known limitations

- **Shadows:** a strong shadow can be bigger than the frisbee (6 frames in one clip). Better light will make shadows *stronger*, so a shadow test is needed next.
- **Dark wall:** the frisbee is nearly invisible in front of the darkest part of the wall at 480p (10 frames). This needs better lighting or a contrasting background.
- **Small sample:** 5 throws per mode from one session, and the settings were chosen after looking at these clips, so this isn't yet a test on unseen data.
- **Orientation not validated:** the ellipse's tilt hasn't been checked, because the hand marks are boxes without an angle.
- **Offline only:** it runs on saved frames (7–18 ms per frame, so real time looks feasible).

## Next steps

1. **Shadow test:** a shadow is darker but keeps the background's colour.
2. **A new recording session in better light,** with the same throws in both camera modes and everyone standing still for the first 2 seconds. This gives a fair 30 vs 60 fps decision and a truly unseen test. For catching, 60 fps is favoured: twice as many positions per throw, and a first prediction after 67 ms instead of 133 ms.
3. **Tracking:** link detections into one flight path.
4. **Later:** check the orientation, add depth for 3D position, trajectory prediction, multiple cameras, real time.

## Code and documents

Repository: `frisbee_vision`. See the [README](../README.md) for every command. Full details: [results.md](results.md),
[detection_methods.md](detection_methods.md) and [next_steps.md](next_steps.md).

| Code | Purpose |
|---|---|
| `detect.py` | The detector |
| `evaluate.py` | The scores above |
| `show_detections.py` | Plays a clip with the detections drawn on it |

Demo videos: [`demos/`](../demos/), with looping previews in the [README](../README.md#demo-videos) (green box = hand mark, red ellipse = detection,
yellow ellipse = detection cut off by the image edge).

