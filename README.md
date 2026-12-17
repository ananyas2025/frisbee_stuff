# frisbee_vision

Classical computer vision (no deep learning) for detecting and tracking a flying
frisbee with one Intel RealSense D455 camera. This is the first part of a larger
project in which a robot arm catches the frisbee.

Current scope: **one camera, colour images only, 2D detection.** Depth is recorded
but not used yet.

## How it works

1. **Record** throws with the camera as ROS bags.
2. **Turn each clip into images**, and check them for lost frames.
3. **Mark the frisbee by hand** in the frames where it is visible: these are the "right answers".
4. **Detect the frisbee** in every frame, with one of two methods that we compared:
   - **A. Background subtraction:** compare each frame with a learned picture of the empty scene.
   - **B. Three-frame differencing:** compare each frame with the frames shortly before and after it.

   Both then take the biggest blob of changed pixels and fit an ellipse to it.
   Neither assumes the frisbee's colour.
5. **Score the detector** against the hand marks ([docs/success_definition.md](docs/success_definition.md)).

## Two detection methods, compared

The camera does not move, so the frisbee can be found by looking for pixels that
change. We built and scored two ways of doing that. Everything after that first
step is shared: the same threshold rule, speck removal, biggest-blob choice,
ellipse fit and scoring. **No method has been chosen yet**: the comparison will be
repeated on new recordings ([DA review of the two methods](docs/da_review_2026-12-17_two_methods.md)).

**A. Background subtraction** (`detect.py`). Learn a picture of the empty scene
from the first second of the clip, then compare every frame with it. The empty
scene is updated slowly (time constant 0.25 s) so that slow changes such as
shadows are absorbed.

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

### Performance (pilot clips, 5 throws + 1 empty clip per mode)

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

**Neither method is clearly better on these clips**
([DA review](docs/da_review_2026-12-17_two_methods.md)):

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

### Where three-frame differencing fails, and how the gap fixes it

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

### Pros and cons

| | A. Background subtraction | B. Three-frame differencing |
|---|---|---|
| **Pros** | Sees the whole disc at any speed, even slow or approaching. No delay. One setting (update speed, in seconds, the same at any frame rate). Higher recall at 480p with the margin used. Slightly better ellipse shape. Faster: 6.7 ms per frame at 480p, 16.4 ms at 720p (one processor core). | No picture of the empty scene needed, so people or objects may be in view at the start. Shadows and light changes that do not move are ignored at once. No false alarms at any margin tested, and higher precision at 480p (fewer wrong detections on the pillar-shadow and edge-clutter clips). |
| **Cons** | Needs the first second to be empty to learn the scene. Slow changes take about 0.25 s to be absorbed. A frisbee that hovers in place slowly fades into the background. Sudden changes (lights switched, camera knocked) create false detections until absorbed. | The gap must suit the speed (above): gap 1 fails at 60 fps. As written, every detection waits for a later frame: 50 ms at 60 fps with gap 3, 5–13% of the frisbee's visible flight. A past-frames-only version (frames t, t-gap, t-2·gap) has no wait and scored 83.8% recall at 480p and 100% at 720p in the DA review, a difference from 86.8% that is not significant; it is not in `three_frame.py` yet. A disc that moves slowly, or hovers, shows little or no change. Slower: 12.5 ms per frame at 480p, 29.7 ms at 720p. |
| **Both** | Keep only the biggest blob, so a bigger moving shadow (such as the frisbee's own) can still win. Need the frisbee's colour to differ from what is behind it. | |

### Why we first expected frame differencing to fail

The original plan was three-frame differencing with consecutive frames (gap 1).
Before testing it, we expected it to fail, for these reasons:

1. **The hollow middle.** A plain-coloured disc that overlaps itself between frames leaves its middle unchanged (diagram above).
2. **The centre lagging behind.** In plain *two*-frame differencing, the blob covers the old and the new position, so its centre is half a step behind the frisbee, always in the same direction.
3. **Slow and approaching throws.** A disc flying towards the camera hardly moves in the image, so little changes between frames.
4. **An early simulation** with consecutive frames gave poor results. The first DA review called this test unfair: it used consecutive frames only, while the standard fix is a larger gap.

What the comparison on real clips showed:

- (1) is real, but only when the disc moves less than about half its length between the compared frames (gap 1 at 60 fps), and a larger gap fixes it.
- (2) applies to two-frame differencing, not to the three-frame version: B's median centre error is as small as A's.
- (3) did not happen on our approach throws (93% recall at 480p with gap 3).
- (4) holds for consecutive frames at 60 fps, but not for consecutive frames at 30 fps, or for a larger gap.

### Other methods considered

| Method | Why it was not used |
|---|---|
| **Colour thresholding** ("find red pixels") | Works only for one frisbee colour, and the red brick wall behind it would also be found. |
| **Hough ellipse detection** (search for ellipse-shaped edges) | Needs clean, sharp edges, but our frisbee is blurred by its motion and the images are grainy in dim light. It also searches over 5 numbers per ellipse (centre x and y, two axes, angle), which is slow. Both methods instead fit an ellipse to the blob's outline with `cv2.fitEllipse`, which is fast and tolerates a blurry outline. A Hough-style fit may still help later to get a better ellipse *shape* for cut-off or broken blobs. |
| **Ready-made background subtractors** (OpenCV's MOG2, KNN) | The same idea as A with more machinery (see [MOG2](#mog2-a-candidate-for-the-shadow-problem) below). With its default settings, MOG2 did clearly worse on our clips: 94% recall / 99% precision at 720p and 73% / 32% at 480p ([review](docs/da_review_2026-12-17_background_update.md)). Its shadow marking may still help, so it will be tried at the shadow test. |
| **Deep learning** | Outside the project's scope (classical computer vision only), and would need thousands of labelled images. |

Both methods use colour (all three channels) instead of grey brightness, because
the red frisbee and the red brick have almost the same brightness but different
colours ([review](docs/da_review_2026-12-16_data.md)).

## Folders

```text
frisbee_vision/
├── record.sh          # step 1: starts the camera and records all the clips
├── view.sh            # watch a recorded clip
├── bag_to_frames.py   # step 2: clip -> numbered PNG images + timestamps, check lost frames
├── label_frames.py    # step 3: mark the frisbee by hand, saved in labels/
├── detect.py          # step 4: the detector (method A, background subtraction)
├── three_frame.py     # step 4: method B, three-frame differencing, and its scores
├── evaluate.py        # step 5: score the detector against labels/
├── show_detections.py # play a clip with the detected frisbee drawn on it
├── labels/            # hand-marked frisbee boxes, one CSV per clip
├── docs/              # brief, recording plan, success definition, reviews
├── recordings/        # clips waiting to be copied to the USB stick (not in git)
└── frames/, results/  # local images and outputs (not in git)
```

Recordings and images are saved on a USB drive (see below): clips in
`/mnt/usb/frisbee_recordings/`, images in `/mnt/usb/frisbee_frames/`.

## Requirements

- Ubuntu 24.04 with ROS 2 Jazzy
- RealSense ROS driver: `sudo apt install ros-jazzy-realsense2-camera`
- OpenCV and NumPy for Python: `sudo apt install python3-opencv python3-numpy`

In every new terminal, for the Python scripts:

```bash
cd ~/frisbee_vision
source /opt/ros/jazzy/setup.bash
```

## 1. Record

Plug in the camera, then:

```bash
./record.sh
```

The script starts the camera and goes through 12 clips: the 6 below at 30 fps
(`720p30`, 1280×720), then the same 6 at 60 fps (`480p60`, 848×480). For each clip:

1. It shows the clip name. Get ready, then press **Enter**.
2. It counts **2... 1... THROW NOW**. Throw on "THROW NOW".
3. It stops by itself 3.5 seconds later.
4. Press **Enter** to keep the clip, or **r** to record it again.

| # | Clip | What to do |
|---|---|---|
| 1 | `empty_01` | Nothing: keep everyone out of view |
| 2 | `side_01` | Throw across the view, 1.5–2 m from the camera, flat |
| 3 | `side_02` | Same again |
| 4 | `side_03` | Same again |
| 5 | `tilt_01` | Across the view, but with the disc clearly tilted |
| 6 | `approach_01` | Thrown 30–45° towards the camera side; catch it well before the camera |

- **The scene:** the thrower stands just outside the view. Don't move the camera or change the lights during a set.
- **Learning the background:** everyone should stay still for the first 2 seconds of each clip, because the detector learns the empty scene from them.
- **Stopping:** stop at any time with **q** (at the prompt) or **Ctrl+C**. Run `./record.sh` again later and it carries on with the missing clips.
- **One set only:** `./record.sh 720p30` or `./record.sh 480p60`.
- **Settings:** exposure, gain and the clip list are at the top of `record.sh`.

Each clip is a ROS bag folder (MCAP format) with colour images, depth images aligned
to them, camera details and per-frame metadata (frame number, exposure, gain).
That's about 0.6 GB per clip.

**Watch a clip:** `./view.sh 720p30_side_01` plays it at quarter speed, on repeat. Add `1` for
normal speed (`./view.sh 720p30_side_01 1`). Run `./view.sh` alone to list the clips.
The camera must be off.

## 2. Turn a clip into images

```bash
python3 bag_to_frames.py 720p30_side_01
```

Prints the frame count and frame rate, the number of frames lost during recording, and
the exposure and gain the camera really used. It then saves `0000.png`, `0001.png`, …
and `timestamps.csv` in `/mnt/usb/frisbee_frames/720p30_side_01/` (about 250 MB per
clip). Always use the timestamps, not the frame numbers, for anything involving time:
lost frames make the gaps uneven.

## 3. Mark the frisbee by hand

```bash
python3 label_frames.py 720p30_side_01 91 120     # first and last frame with the frisbee
```

1. **Your boxes:** in every 5th frame, drag a box around the frisbee and press **Enter**. Press **c** if there's no frisbee.
2. **The tool's guesses:** it fills in the frames between. For each guess, press **Enter** if the green box fits, **d** to draw it again, or **c** for no frisbee.
3. **Saving:** the boxes go to `labels/720p30_side_01.csv`, one line per frame: `frame,x,y,width,height`, with an empty box meaning no frisbee.

It refuses to overwrite an existing file, so delete it first to redo a clip.

## 4. Detect the frisbee

**Method A, background subtraction:**

```bash
python3 detect.py 720p30_side_01
```

Prints one line per detection: frame, centre, ellipse axes and angle. The steps,
one function each in `detect.py`:

| Function | What it does |
|---|---|
| `make_background` | Empty-scene image: the median of the smoothed frames of the first second |
| `measure_threshold` | Threshold = 1.25 × the noise level of those frames. It adjusts itself to the room and camera settings |
| `colour_difference` | How different each pixel's colour is from the empty scene |
| `find_frisbee` | Keeps pixels above the threshold, removes specks, takes the biggest blob (at least 0.01% of the image), fits an ellipse. Flags it as *partial* if it comes within 1.5% of the image width of the edge: its shape is then wrong and its centre lies inward. The 1.5% was chosen on only 6 examples and caught 75% of cut-off discs on clips it was not tuned on (see the edge-flag DA review) |
| `update_background` | Blends each frame into the empty scene, so slow changes like shadows and daylight are absorbed (time constant 0.25 s) |

**Method B, three-frame differencing:**

```bash
python3 three_frame.py     # scores gaps of 1 to 4 frames on all clips, about 6 minutes
```

| Function | What it does |
|---|---|
| `three_frame_difference` | For each pixel of frame t: the smaller of its colour differences to frame t-gap and to frame t+gap, so only pixels that changed in both comparisons stand out |
| `detect_clip_three_frame` | Like `detect_clip`: measures the threshold from the first second in the same way, then runs `find_frisbee` (from `detect.py`) on every frame's three-frame difference |

`evaluate()` takes the detector to score as an option, so both methods are scored
by exactly the same rules.

## 5. Score the detector

```bash
python3 evaluate.py                  # all labelled clips + empty clips, about 1 minute
python3 evaluate.py 720p30_side_01   # one clip
```

Compares every frame with the hand marks, using the targets in
[docs/success_definition.md](docs/success_definition.md). A detection is correct
if its centre is within a quarter of the frisbee's width of the hand-marked centre.
False alarms are counted in the frisbee-free frames of the throw clips and in
the two empty clips (`empty_01`), where nothing should ever be detected.

**Current results of method A (pilot clips, 17 Dec 2026).** For method B, see
[Two detection methods, compared](#two-detection-methods-compared).

| | Recall (≥ 90%) | Precision (≥ 95%) | False alarms (≤ 1/100) | Centre error (≤ 10% of width) | |
|---|---|---|---|---|---|
| 720p30, 5 throws + 1 empty clip | 100% | 100% | 0 | 5.1% | PASS |
| 480p60, 5 throws + 1 empty clip | 90.7% | 94.9% | 0.1 | 3.5% | not yet |

The remaining 480p misses are the frisbee's shadow on a white pillar (picked
instead of the frisbee because it was the bigger blob) and a disc that is nearly
invisible on a dark wall. The difference between the two modes
comes from the throws, not from resolution or frame rate
([review](docs/da_review_2026-12-17_e5_results.md)).

**See the detections:**

```bash
python3 show_detections.py 720p30_side_01        # plays in a window at quarter speed
python3 show_detections.py 720p30_side_01 save   # saves /mnt/usb/frisbee_demo/720p30_side_01.mp4
```

Red ellipse = detector (yellow = partial, near the image edge), green box = hand mark. In the window: space = pause, q = quit.

## Limitations

**What the detector cannot handle yet** (both methods, unless stated)

- **Shadows and other moving things.** Both methods keep only the biggest blob of changed pixels. If a shadow (of the frisbee, the thrower or anyone else) or a person in view makes a bigger blob than the frisbee, that is reported instead. This happened with the pillar shadow at 480p, and in brighter light shadows get darker, so this will get worse.
- **Low contrast.** The frisbee is found only where its colour differs from what is behind it. In front of a similar colour (the dark wall at 480p) it can disappear.
- **Blobs that break apart.** When parts of the disc are faint, its blob can split into pieces. Only the biggest piece is kept, so the ellipse is too small or wrongly shaped.
- **Cut-off discs.** `fitEllipse` always returns an ellipse, even for half a disc. Near the image edge, detections are flagged *partial*: their shape is wrong and their centre lies inward. The flag misses some cut-off discs (about 25% on clips it was not tuned on).
- **A still camera and a calm start.** The camera must not move. Method A needs nothing moving in view during the first second, when the empty scene is learned. Method B uses the first second only to measure the camera's noise.
- **Slow or hovering objects.** Method A slowly takes anything that stays still into the background (time constant 0.25 s). Method B sees only change, so a slow disc shows little of it. A frisbee that slows down or hovers would fade from the detections with either method.
- **Delay (method B).** Each detection has to wait for the frame `gap` frames later: 50 ms at 60 fps with gap 3.

**What has not been tested yet**

- **Tuned and tested on the same clips.** All scores come from the same 10 clips the methods were developed on. Most settings measure themselves (threshold, background), but some choices, such as the edge margin, method A's update speed and method B's gap, were made while looking at these clips. A fair test needs new clips.
- **One pilot session.** One room, dim light, one red frisbee, throws at about 1.5–2 m. The camera settings (exposure 10 ms to match 50 Hz mains lighting, gain 96) were chosen by hand for this room.
- **Unmatched throws.** The 720p and 480p throws were different throws, so the two modes cannot be compared fairly yet.
- **Few frames.** Each mode has only a few hundred frisbee frames, so the scores are uncertain by several percent (see the ranges printed by `evaluate.py`).
- **One person's hand marks.** The marks come from one person; most were filled in by the tool between every 5th frame and then checked by eye. Frames where the frisbee touches the image edge are not scored.

**What it does not do yet**

- 2D only: no depth, no 3D position.
- One camera.
- No tracking: each frame is handled on its own.
- No disc orientation: the ellipse's angle has not been checked against reality.
- Not real-time yet: it runs on saved images. Per frame, on one processor core, method A takes 16 ms at 720p and 7 ms at 480p, and method B 30 ms and 12.5 ms, so both can keep up with the camera.

## MOG2: a candidate for the shadow problem

OpenCV's `cv2.createBackgroundSubtractorMOG2` is a ready-made background subtractor
(Zivkovic, 2004, building on Stauffer & Grimson, 1999). It works like ours, with two additions:

- **Several possible background colours per pixel.** Instead of one background
  colour, each pixel remembers a few typical colours (each a bell curve with a
  weight for how often it is seen). A new colour that matches a frequent one is
  background; anything else is foreground. This helps with backgrounds that
  change back and forth, like flickering screens or moving leaves. Our scene
  hardly needs it.
- **Shadow marking** (`detectShadows=True`). A shadow makes a surface **darker but
  keeps its colour tone**: a shadowed red brick is still red, just dimmer. MOG2
  checks each foreground pixel for exactly that, and marks such pixels as "shadow"
  (value 127 in its mask) instead of "object" (255). The shadow pixels can then be
  ignored before the biggest blob is chosen. The risk: a dark frisbee on a light
  wall can also look like "the same colour, only darker", and be removed with
  the shadows.

It also keeps updating its background, set by its `history` (how many frames it
remembers), much like our `update_background`.

At the shadow test, it will be compared with our detector on clips with strong
shadows. A simpler alternative is to add the same "darker but same colour" test
to our own detector.

## USB stick

`record.sh` records to `recordings/` and, at the end of each set, copies the
clips to `/mnt/usb/frisbee_recordings/` if the USB drive is open there. It
deletes the laptop copy only after checking that the USB copy is identical.

Open the stick (once after each restart or replug):

```bash
lsblk                                                 # find the stick: sda1 or sdb1 (use that name below)
sudo mkdir -p /mnt/usb
sudo mount -o uid=1000,gid=1000 /dev/sda1 /mnt/usb
```

Before unplugging it: `sudo umount /mnt/usb`.

## Documents

| Document | Contents |
|---|---|
| [summary_v1.md](docs/summary_v1.md) | **One-page summary of detector version 1** |
| [walkthrough.md](docs/walkthrough.md) | **Every script and function explained, and why each approach was chosen** |
| [project_brief.md](docs/project_brief.md) | The project and its goals |
| [recording_plan.md](docs/recording_plan.md) | Camera setup, lighting, which clips to record |
| [success_definition.md](docs/success_definition.md) | What counts as a correct detection, and why |
| [experiment_log.md](docs/experiment_log.md) | Setup notes per recording session |
| `da_review_*.md` | Independent reviews of the plan, the data and the results |

## Next steps

1. **Shadow test:** stop shadows from being picked instead of the frisbee. One option to try is OpenCV's MOG2 with its shadow marking switched on (see the MOG2 section above).
2. **New recording session:** better light, everyone still for the first 2 seconds, and matched throws in both camera modes. Compare methods A and B again on these new clips, which neither was tuned on, with all settings fixed beforehand and each method's threshold margin chosen fairly. The DA review suggests throws at three speeds (about 2, 5 and 8 m/s), with an empty and a busy first second, plus throws straight at the camera. A combination of the two methods, as in Collins et al. (2000), is a further option.
3. **Tracking:** link detections across frames into a flight path.
4. **Later stages:** disc orientation from the ellipse, depth, multiple cameras, real time.
