# How the frisbee detector works: a walkthrough

This document explains every script and function in the project, from recording
to the final scores, and why each approach was chosen over the alternatives. For
the short version, see [summary_v1.md](summary_v1.md); for the commands, see the
[README](../README.md).

## The big picture

```
record.sh ──► clip (ROS bag) ──► bag_to_frames.py ──► numbered images (PNG)
                                                         │
                       label_frames.py ◄─────────────────┤  (frisbee marked by hand)
                              │                          │
                              ▼                          ▼
                       labels/*.csv               detect.py  (finds the frisbee)
                              │                          │
                              └──────► evaluate.py ◄─────┘  (scores detect.py against the marks)
                                       show_detections.py   (draws both on the video)
```

There are four stages:

1. **Record** the throws.
2. **Turn** the recordings into plain images.
3. **Mark** by hand where the frisbee really is: the "answer key".
4. **Detect** the frisbee automatically, then **score** the detector against the answer key.

---

## 1. Recording: `record.sh`

One command records 12 clips: 6 kinds (1 empty scene, 3 side throws, 1 tilted
throw, 1 throw towards the camera), each in 2 camera modes.

**Why ROS bags.** ROS is the software framework the robot arm will use. Its
recorder (a "bag") stores everything the camera sends, each piece with the exact
time it was captured:

- colour images;
- depth images, aligned to the colour images (saved for the later 3D stage);
- camera calibration;
- per-frame metadata.

A bag can also be replayed as if the camera were live, which will help test
real-time code later.

### Camera settings

| Setting | Value | Why |
|---|---|---|
| Auto exposure | off | Auto exposure keeps changing the brightness. The detector compares each frame with a learned "empty scene", so any brightness change would look like an object. |
| Exposure | 10 ms | Lab lights flicker 100 times a second (see below). 10 ms is exactly one flicker cycle, so every frame gets the same amount of light. It is also short enough to limit motion blur. |
| Gain | 96 (of 128) | Makes the dim image bright enough to see (see below). The cost is grainier images. |
| Auto white balance | off | Otherwise the colours would shift during a clip. |

**Why lights flicker at twice the mains frequency.** Mains voltage swings positive
and negative 50 times a second (in India). A lamp's brightness follows the
*power*, which peaks at both the positive and the negative peak:

```
voltage:     /\    /\        (50 cycles per second)
               \/    \/
brightness:  /\/\/\/\/\      (100 peaks per second)
```

So the light pulses every 10 ms. A 10 ms exposure always collects exactly one full
pulse. With 7 ms, some frames would catch a peak and others a dip, and the
detector would see the flicker as change. With 60 Hz mains (e.g. the US), the
exposure would have to be 8.3 ms. Some modern LED lights hardly flicker at all.

**What the gain is for.** A 10 ms exposure in a dim room collects very little light.
Without gain, pixel values come out tiny (perhaps 5–30 out of 255):

```
frisbee pixel (12, 10, 25)  vs  wall pixel (10, 9, 20)  →  difference ≈ 5 levels
```

Pixel values are whole numbers, so contrast smaller than one level is lost.
Gain amplifies the signal *before* it is turned into whole numbers:

```
frisbee pixel (60, 50, 125)  vs  wall pixel (50, 45, 100)  →  difference ≈ 26 levels
```

Gain also amplifies the camera's grain. The detector copes with that by measuring
the grain in every clip (`measure_threshold`, below). So:

- **gain** makes the image bright enough to see anything;
- **the threshold** copes with the grain that gain adds.

**Gain is a fixed camera setting**, chosen by hand for this dim room. It is not fitted to the
clips. The detector does not depend on its value, because the threshold adapts to
the grain. In a new room you choose the gain once, so the image is reasonably
bright without washing out. There are three ways to get a brighter image:

| More… | Cost |
|---|---|
| exposure time | more motion blur; must stay a multiple of 10 ms because of the flicker |
| gain | more grain |
| light in the room | none, so it is the best option |

**Why two modes, 720p at 30 fps and 480p at 60 fps.** The camera cannot record
colour at 1280×720 and 60 fps, so we had to choose between more detail (720p)
and more frames per second (60 fps). We recorded both to compare. For catching,
60 fps is favoured: a new position every 17 ms instead of every 33 ms, so a
prediction is possible sooner.

### Functions

- **`start_camera`** starts the camera program with the settings above, and waits until it reports that it is ready.
- **`record_clip`** records one clip:
  1. checks there are at least 2 GB of disk space;
  2. waits for Enter;
  3. starts the recorder and counts "2… 1… THROW NOW";
  4. records 3.5 s more and stops;
  5. asks whether to keep the clip or record it again.

  A safety timer force-stops any clip after 20 s.
- **`stop_camera`** sends the stop signal to the camera's whole *process group*. `ros2 run` starts the camera as a child program, and a stop signal sent only to `ros2 run` would leave the camera running in the background (a "ghost" process).
- **`move_to_usb`** copies the clips to the USB drive, checks that the copy is identical, and only then deletes the laptop copy.
- **`cleanup`** runs whenever the script ends (finished, q, Ctrl+C or an error). It stops everything, and deletes a clip that was cut off half-way.

Clips that already exist are skipped, so an interrupted session can simply be
started again.

**`view.sh`** replays a clip in a viewer window, at quarter speed by default.

---

## 2. Turning recordings into images: `bag_to_frames.py`

**Why.** Reading ROS bags needs ROS. Plain numbered images can be read by any
Python script with one line of OpenCV, which keeps everything after this point
simple.

**Why PNG, not JPEG.** PNG is lossless. JPEG compression adds small blocky errors
that change slightly from frame to frame, and the detector would see them as
changes in the scene.

### Functions

- **`read_color_frames(clip)`** reads every colour image and its timestamp from the bag. It converts the colours from RGB to BGR order (what OpenCV expects), and drops a *stale first frame* (below).
- **`check_frames(clip, frames)`** uses the camera's per-frame notes to report:
  - **lost frames:** the camera numbers every frame, so a jump from 41 to 43 means frame 42 was lost;
  - the **exposure and gain actually used**, which confirms the camera obeyed the settings.
- **`save_frames(frames, folder)`** saves `0000.png`, `0001.png`, … and `timestamps.csv` (when each image was taken).

**Stale first frames.** `record.sh` keeps the camera running for a whole set of
6 clips. Only the recorder starts and stops for each clip, so between clips the
camera keeps taking pictures that nobody saves. In 3 of the 12 clips, the first
image the recorder received was an old one, from seconds before the recording
started. Illustrative timestamps:

```
image 0:  10:15:03.20   ← seconds older than the rest
image 1:  10:15:07.85
image 2:  10:15:07.88   ← then every 1/30 s, as expected
```

The most likely explanation is that the image stream hands a newly connected
recorder the last image it was holding. The timestamps show clearly that the
image is old; the exact mechanism inside ROS was not confirmed. That image shows a different moment, so
`read_color_frames` drops any first image more than 1 s older than the next one.
Otherwise the learned "empty scene" could include a frame from a different moment,
and speed calculations would see a fake 4-second gap.

**Why keep timestamps.** Speed calculations need real time, not frame counts:
one lost frame would make "1 frame = 1/30 s" wrong. The detector also computes
the frame rate from the timestamps.

---

## 3. Marking the frisbee by hand: `label_frames.py`

**Why mark by hand.** Without knowing where the frisbee really is, we cannot tell
whether the detector is right. The hand marks are the ground truth it is scored
against. An automatic labelling tool would mean grading one algorithm with another
that makes similar mistakes.

**Saving effort.** You draw a box in every 5th frame only. The tool guesses the
boxes in between, and you check each guess.

### Functions

- **`mark_frame(image)`** shows a frame. You drag a box around the frisbee, or press c for "no frisbee". It returns `(x, y, width, height)` or `None`.
- **`fill_in(box_a, box_b, fraction)`** guesses a box between two marked frames (below).
- **`review_frame(image, guess)`** shows the guess in green. Enter accepts it, d means draw it again, c means no frisbee.
- **`label_clip(name, first, last)`** runs the whole process and saves `labels/<clip>.csv`. It refuses to overwrite an existing file.

**`fill_in`, worked example.** A box is 4 numbers: x and y (top-left corner),
width and height.

```
frame 100: x=200, y=300, width=60, height=40     (drawn by hand)
frame 105: x=450, y=280, width=70, height=40     (drawn by hand)
```

Frame 102 is 2 of the 5 steps along: `fraction = (102 − 100) / (105 − 100) = 0.4`.
Each number moves 40% of the way:

```
x      = 200 + (450 − 200) × 0.4 = 300
y      = 300 + (280 − 300) × 0.4 = 292
width  =  60 + ( 70 −  60) × 0.4 =  64
height =  40 + ( 40 −  40) × 0.4 =  40
```

This assumes the frisbee moves in a straight line at a steady speed over 5 frames
(1/6 s at 30 fps), which is nearly true over such a short time. When it is not,
the green box is visibly off and you redraw it.

### What counts as "correct"

From [success_definition.md](success_definition.md). D is the frisbee's width in the image, taken from
the hand-drawn box (about 80 px at 720p). A detection is **correct** if its centre
is within **0.25 × D** of the box's centre: about 20 px, or 7 cm, at 720p.

**Why 0.25 × D.** Published ball-tracking work (e.g. TrackNet) accepts about one
ball width. But those balls are 5–30 px across. One frisbee width is 27 cm, which
would accept a detection on the rim, useless for catching. A quarter is strict,
but still larger than errors we cannot avoid: inaccurate clicking, and motion
blur stretching the disc. A fraction of D also works at any resolution or distance.

| Target | Value |
|---|---|
| Recall: found in the frames where it is visible | ≥ 90% |
| Precision: detections that are right | ≥ 95% |
| False alarms | ≤ 1 per 100 frisbee-free frames |
| Median centre error | ≤ 10% of D |
| Longest run of missed frames | ≤ 100 ms |

---

## 4. The detection methods

We built and compared two methods. No choice has been made between them yet.

### Method A: background subtraction

Think of a "spot the difference" puzzle. With a photo of the empty room, anything
in a new photo that differs from it must be something new, such as the frisbee.

1. **Learn** a picture of the empty scene: the *background*.
2. **Compare** each new frame with it, pixel by pixel.
3. **Keep** the pixels that differ by more than the camera's noise.
4. **Group** neighbouring "different" pixels into blobs. The biggest blob is taken to be the frisbee.

This works only because the camera does not move. If it did, every pixel would
change.

### Method B: three-frame differencing (`three_frame.py`)

Compare each frame with the frame `gap` frames before and the frame `gap` frames
after it. **`three_frame_difference(before, current, after)`** takes, for each pixel,
the *smaller* of its two colour differences. Where the frisbee is now, the pixel
differs from both other frames. Where it only was (or only will be), it differs
from just one of them, so taking the smaller keeps only the frisbee's current
position. **`detect_clip_three_frame(name, gap)`** works like `detect_clip`:
the threshold is measured from the first second in the same way, and the same
`find_frisbee` is run on every frame. `gap = 1` means three consecutive frames,
the classic version and the project's original plan.

### Other methods considered

| Method | Why we did not use it |
|---|---|
| **Colour thresholding** ("find red pixels") | Works only for one frisbee colour, and the red brick wall would also be found. |
| **Hough ellipse detection** (search for ellipse-shaped edges) | Needs clean, sharp edges, but our frisbee is blurred by motion and grainy in dim light. It searches over 5 numbers per ellipse (centre x and y, two axes, angle), which is slow. We fit an ellipse to the blob's outline with `cv2.fitEllipse` instead, which is fast and tolerates a blurry outline. |
| **Ready-made background subtractors** (OpenCV's MOG2) | Same idea, more settings, harder to explain step by step. With default settings it did clearly worse on our clips: 73% recall / 32% precision at 480p, against 93% / 93% for ours ([review](da_review_2026-12-17_background_update.md)). Its shadow marking may still help (section 9). |
| **Deep learning** | Outside the project's scope (classical computer vision), and would need thousands of labelled images. |

### How the two compare

Scored by the same rules on the same clips (recall / precision, %; full tables in
the [README](../README.md#two-detection-methods-compared)):

| Method | 720p30 | 480p60 | Delay |
|---|---|---|---|
| A. Background subtraction | 100 / 100 | 90.7 / 94.9 | none |
| B. Three-frame, gap 1 (consecutive) | 97.6 / 100 | 38.2 / 65.0 | 1 frame |
| B. Three-frame, gap 3 | 100 / 100 | 86.8 / 96.7 | 3 frames (50 ms at 60 fps) |

**Why gap 1 fails at 60 fps: the hollow middle.** A frisbee is one plain colour.
Where the disc covers the same pixels in two compared frames, nothing changes there:

```
frame t-1:    ●●●●●●
frame t:        ●●●●●●            moved by 1/3 of its width
changed:      ●●    ●●            only thin crescents; the middle is missing
```

At 30 fps the disc moves about 0.6 of its width per frame, so most of it lands on
new pixels. At 60 fps it moves only about 0.3 of its width, and mostly crescents
are left. Comparing frames further apart (gap 2–3) increases that movement, and
recall recovers. The right gap therefore depends on the frame rate
and on the throw's speed and distance: B works once the disc moves at least about
half its own length between the compared frames. Each extra frame of gap delays every
detection by one frame, because the method must wait for frame t+gap.

**Why we first expected frame differencing to fail.** Before testing it, we expected:

1. the hollow middle (above);
2. the centre lagging behind the frisbee, as in plain *two*-frame differencing, where the blob covers both the old and the new position;
3. approaching throws vanishing, because they hardly move in the image;
4. and an early simulation with consecutive frames gave poor results.

The first DA review called that simulation unfair (consecutive frames only). On real
clips:

- (1) is real for gap 1 at 60 fps, and a larger gap fixes it;
- (2) does not apply to the three-frame version: its centre error is as small as A's;
- (3) did not happen (93% recall on the 480p approach throw with gap 3).

**Pros and cons in short:**

- **A:** sees the whole disc at any speed and adds no delay, but needs an empty first second to learn the scene.
- **B:** needs no picture of the empty scene and ignores still shadows at once, but needs a gap that suits the speed and delays every detection.

Both keep only the biggest blob, so a bigger moving shadow can win with either.
At 480p, B made fewer wrong detections (the pillar shadow and edge-clutter clips)
but missed more frames (the dark wall). A paired test gives p = 0.057, so neither is
clearly better on these clips, and B's result improves with a lower threshold margin
(the shared rule was designed for A). Details in the
[DA review of the two methods](da_review_2026-12-17_two_methods.md).

### Why colour and not grey

The red frisbee and the red brick have almost the same *brightness*. In a grey
image the frisbee nearly vanishes. Their *colours* differ, so the detector uses
all three colour channels ([review](da_review_2026-12-16_data.md)).

---

## 5. The detector: `detect.py`

### Settings

| Setting | Value | Meaning |
|---|---|---|
| `LEARN_SECONDS` | 1.0 | The empty scene is learned from the first second of each clip (the clips start without the frisbee). |
| `UPDATE_SECONDS` | 0.25 | How fast the background follows slow changes. |
| `MIN_AREA` | 0.0001 | Blobs smaller than 0.01% of the image are ignored: 92 px at 720p, while the frisbee covers thousands of pixels. |
| `EDGE_MARGIN` | 0.015 | Blobs this close to the image edge are flagged "partial". |

### `smooth(image)`

Blurs each image slightly (5×5 pixels). At gain 96 the image is grainy, and the
grain changes every frame. Without the blur, thousands of single pixels would look
"different". Every image gets the same blur, so comparisons stay fair.

### `make_background(images)`

Builds the empty-scene picture from the first second. Take one pixel and look at
its value in those frames (in reality 3 colour numbers; one here for simplicity):

```
100, 101, 99, 100, 102, 98, 100, 35, 40, 100, 101, 99, ...
                                  ↑   ↑  something passed for 2 frames
```

- The **average** would be pulled down by the 35 and 40, leaving a faint "ghost".
- The **median** sorts the values and takes the middle one: still **100**, the true wall colour.

`make_background` takes the median of every pixel and colour channel at once
(`np.median(stack, axis=0)`), after smoothing each frame. Anything that appeared in
fewer than half of the frames does not show up in the background.

### `colour_difference(image, background)`

How different each pixel's colour is from the background: the straight-line
distance between the two colours, `√(ΔB² + ΔG² + ΔR²)`. One number per pixel.

### `measure_threshold(images, background)`

Decides how different is "different enough". Even in an empty scene, no pixel
exactly equals the background, because the camera adds grain. So:

1. In the empty frames of the first second, every difference is pure noise:
   30 frames × 921,600 pixels ≈ 27 million noise values at 720p.
2. Find the value 99.9% of them stay below: about **17.2** at 720p. Only 1 noise
   pixel in 1,000 goes higher, and those are scattered single pixels that the
   speck removal deletes.
3. Add a 25% safety margin: 17.2 × 1.25 = **21.5**, the threshold (19.2 at 480p).

The 99.9% point is used instead of the largest noise value, because the largest is
one freak pixel and varies a lot between clips. This is measured fresh in every
clip. In a brighter room the grain is lower, so the threshold comes out lower and
fainter objects can be detected. The 99.9% and 25% are fixed rules, not
re-fitted per clip.

### `update_background(background, image, rate)`

The background is learned in the first second, but the scene keeps changing. In
the pilot clips a person's shadow moved away from a door, so the door brightened.
With a frozen background, the door would stay "different" and could be picked
instead of the frisbee. So after each frame the background is nudged a little
towards the current frame:

```
new background = (1 − rate) × old background + rate × current frame
```

**Example** at 30 fps (rate 0.133): a background pixel is 100, and a shadow makes it
70 from now on.

```
frame 1: 0.867 × 100 + 0.133 × 70 = 96
frame 2: 0.867 ×  96 + 0.133 × 70 = 92.5
after 0.25 s (8 frames): ≈ 81  → about two-thirds of the change absorbed
after 0.75 s:            ≈ 71  → almost fully absorbed
```

**The frisbee is not absorbed** because it crosses any pixel in 2–4 frames. The
background moves only about a third of the way towards the frisbee's colour before
the frisbee has gone. It can leave a faint trail for a frame or two, but the measured
average centre offset is under 3% of D. The flip side: a frisbee that *hovers in
place* would slowly be absorbed.

**How the rate was chosen.** It is set as a time, `UPDATE_SECONDS = 0.25`, and
converted per frame rate:

```
rate = 1 / (0.25 s × frames per second)
30 fps: 1 / 7.5 = 0.133        60 fps: 1 / 15 = 0.067
```

A time behaves the same at both frame rates; a per-frame percentage does not.
DA review 4 measured the scores for several speeds (recall / precision, %):

| Update speed | 720p | 480p | What happens |
|---|---|---|---|
| none (fixed background) | 100 / 91 | 32 / 5 | Shadows and drift become false detections |
| slow (~1.7 s at 30 fps) | 100 / 100 | 94 / 51 | Too slow: the door shadow is still detected |
| **medium (0.16–0.33 s)** | **100 / 100** | **93 / 91–93** | **Best** |
| fast (~0.1 s) | 99 / 99 | 81 / 82 | Too fast: the frisbee starts being absorbed |

0.25 s sits in the middle of the best range. Updating the background like this
is standard practice (Stauffer & Grimson 1999; Toyama et al., Wallflower, 1999),
because light and shadows change in every real scene. It is not a fix for this one
door. The 0.25 s itself was measured on the pilot clips only.

### `find_frisbee(difference, threshold, min_area)`

1. **Mask:** pixels above the threshold become 1 ("different"), the rest 0.
2. **Opening (3×3):** removes isolated specks of leftover noise.
3. **Blobs:** finds the outline of each connected group of "different" pixels.
4. **Biggest blob:** assumed to be the frisbee. This is the main weakness: a bigger shadow or person wins.
5. **Size check:** blobs below `min_area` are ignored.
6. **`cv2.fitEllipse`:** fits an ellipse to the outline. A tilted circle always looks like an ellipse in the image, and its shape and angle tell us about the disc's tilt, which catching will need. `fitEllipse` always returns an ellipse, even for half a disc, hence step 7.
7. **Partial flag:** if the blob comes within 1.5% of the image width of the edge
   (19 px at 720p, 13 px at 480p), the detection is flagged *partial*. Its shape is
   then wrong, and its centre is the centre of the visible part only, so it lies
   inward of the true centre. A margin is needed because the faint edge of a cut-off
   disc often fails the threshold, so the blob stops short of the border. The 1.5%
   was chosen by eye on 6 examples. It catches about 75% of cut-off discs on clips it was not tuned on,
   and no simpler rule did better ([review](da_review_2026-12-17_edge_flag.md)).

It returns `(ellipse, partial)`, or `None` if nothing was found. The ellipse is
what `cv2.fitEllipse` returns:

```
((centre_x, centre_y), (axis_1, axis_2), angle)
   e.g. ((1211, 413), (21, 69), 110)
```

- **centre:** pixels from the top-left corner (x to the right, y downwards);
- **axes:** the ellipse's full width along each of its two axes, in pixels;
- **angle:** its rotation in degrees.

### Helpers

- **`frames_per_second(folder)`** computes the frame rate from the timestamps.
- **`load_frame(folder, number)`** reads one PNG.
- **`detect_clip(name)`** runs the detector on one clip:
  1. learn the background and threshold from the first second;
  2. for every later frame: colour difference → `find_frisbee` → `update_background`;
  3. return `{frame number: (ellipse, partial) or None}`.

  Frames are read one at a time and never saved.

**Printing the results.** `python3 detect.py 720p30_tilt_01` prints one line per
detection:

```
frame 109: centre (1238, 414), axes 14 x 41 px, angle 115  (partial: at the image edge)
frame 110: centre (1211, 413), axes 21 x 69 px, angle 110
```

---

## 6. Scoring: `evaluate.py`

- **`read_labels(name)`** reads the hand marks into `{frame: box or None}`.
- **`evaluate(name)`** runs `detect_clip` and compares every frame with the marks.
  - **During the flight**, each frame is counted as one of:
    - *correct*: within 0.25 × D;
    - *missed*: nothing detected, or too far off;
    - *wrong*: too far off, which counts as missed **and** as a false detection.
  - **Outside the flight**, any detection is a *false alarm*.
  - **Frames that are not scored:**
    - frames marked "no frisbee" during the flight;
    - frames whose box is within 5 px of the image edge (the frisbee is partly out of view, so even the box's centre is not the true centre);
    - the 3 frames just before and after the marked range, where part of the frisbee may be in view.
  - **Empty clips** (no labels file) count as frisbee-free throughout: every detection there is a false alarm.
  - It also records the longest run of missed frames, in seconds.
- **`likely_range(successes, total)`** gives the 95% confidence range (Wilson interval, below).
- **`report(...)`** prints the scores next to the targets, plus PASS or fail.
- **The main part** scores each clip, then adds them up per camera mode.

**The Wilson interval.** A coin that lands heads 9 times in 10 does not land heads exactly
90% of the time. With so few throws the true rate could be anywhere from about
60% to 98%, and more throws narrow that range. Our scores come from a few hundred
frames, so they have the same uncertainty. The Wilson interval is a standard formula
that turns "successes out of total" into the range the true value probably lies
in (95% confidence):

- 720p recall 100% → probably 95.7–100%;
- 480p precision 94.9% → probably 90.8–97.2%.

That range includes the 95% target, which is why 480p is called "borderline". The
simpler "± 2 standard errors" formula breaks near 100%: at 100% it gives "± 0",
claiming certainty from a handful of frames. Wilson does not.

## 7. Seeing it: `show_detections.py`

Runs the detector, then plays the clip at quarter speed with the overlays:
- the hand-marked box in green;
- the detected ellipse in red, or yellow if partial;
- the frame number.

**`draw(...)`** puts the overlays on one frame. With `save`, it writes an MP4 to the
USB drive (`/mnt/usb/frisbee_demo/`) instead of showing a window.

---

## 8. Results and speed

**Results** (5 throw clips + 1 empty clip per mode, 17 Dec 2026):

| | Recall | Precision | False alarms per 100 empty frames | Median centre error | Verdict |
|---|---|---|---|---|---|
| 720p30 | 100% | 100% | 0 | 5.1% of D | PASS |
| 480p60 | 90.7% | 94.9% | 0.1 | 3.5% of D | borderline |

The empty clips gave no false alarms (0 of 142 frames at 720p, 0 of 288 at 480p).
The remaining 480p failures:

- a frisbee shadow on a white pillar, picked because it was the bigger blob;
- a disc almost invisible against a dark wall;
- small blobs at the image edge.

The difference between the modes comes from the throws, not from resolution or
frame rate: three of the 480p throws were faster, further away, and passed the
dark wall and the pillar ([review](da_review_2026-12-17_e5_results.md)).

**Speed** (measured on one core of the laptop's AMD Ryzen 7, not including reading
the image files):

| Step | 720p | 480p |
|---|---|---|
| Blur + colour difference | 12.3 ms | 5.0 ms |
| `find_frisbee` | 0.9 ms | 0.4 ms |
| `update_background` | 3.3 ms | 1.3 ms |
| **Total per frame** | **16.4 ms** (a frame arrives every 33 ms) | **6.7 ms** (every 17 ms) |

It keeps up with the camera without any optimisation. NumPy and OpenCV run the
per-pixel work in compiled code, not in Python loops. Possible speed-ups:

- blur each frame once instead of twice;
- use more of the 16 cores;
- once tracking exists, search only a small window around the predicted position.

The later steps are cheap by comparison:

- the D455 computes depth on its own chip;
- 3D position and a Kalman filter for one object take well under a millisecond.

For catching, the limit is more likely the arm's travel time and how early a good
prediction exists: the frisbee was visible for only 0.5–1.0 s in the pilot clips.

---

## 9. Limitations and next steps

The full list of limitations is in the [README](../README.md#limitations). The most
important:

- **Shadows.** Only the biggest blob is kept, so a shadow or person bigger than
  the frisbee is reported instead. In brighter light, shadows get darker.
- **Low contrast, broken blobs, cut-off discs.** These cause the remaining misses
  and bad shapes.
- **Tuned and tested on the same 10 pilot clips**, from one session in dim light
  with one red frisbee. A fair test needs new clips.
- **2D, one camera, no tracking, not running live yet.**

**Shadow test, and MOG2.** OpenCV's MOG2 background subtractor can mark shadows. A
shadow makes a surface darker but keeps its colour tone (a shadowed red brick is
still red), and MOG2 labels such pixels "shadow" instead of "object". They could
then be ignored before the biggest blob is chosen. The risk is that a dark frisbee
on a light wall looks the same and is removed too. The alternative is to add the
same "darker but same colour" test to our own detector. Both will be compared.

**Next steps:**

1. **Shadow test.**
2. **New recording session:**
   - better light;
   - everyone still for the first 2 seconds;
   - the same throws recorded in both camera modes;
   - 60 fps as the main mode.
3. **2D cleanup tracking** in each camera: predict where the frisbee should be from its last positions, accept only nearby blobs (rejecting shadows and stray blobs), bridge single missed frames, and give partial detections less weight.
4. **3D position**, from D455 depth or several cameras: test which is more accurate on real throws.
5. **Orientation:** check the ellipse's angle against the disc's real tilt.
6. **3D tracker with a physics model** (a frisbee's spin and tilt create lift), predicting the catch point.
7. **Real time**, connected to the arm.
