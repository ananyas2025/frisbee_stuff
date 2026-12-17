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
4. **Detect the frisbee** in every frame:
   - learn what the empty scene looks like;
   - find the biggest blob whose colour differs from it;
   - fit an ellipse to that blob.

   The method doesn't assume the frisbee's colour.
5. **Score the detector** against the hand marks ([docs/success_definition.md](docs/success_definition.md)).

## Why this method

The camera does not move, so the simplest reliable way to find a moving object is
**background subtraction**: learn what the empty scene looks like, then flag every
pixel that looks different from it. The alternatives we considered:

| Method | Why we did not use it |
|---|---|
| **Colour thresholding** ("find red pixels") | Works only for one frisbee colour, and the red brick wall behind it would also be found. |
| **Frame differencing** (compare each frame with the previous one) | A moving disc gives two half-blobs or a hollow ring (only the parts that changed between the two frames), and the centre lands between the old and new positions. That error always points the same way, so it does not average out when a flight path is fitted. A disc that moves slowly, or towards the camera, barely shows up at all. |
| **Hough ellipse detection** (search for ellipse-shaped edges) | Needs clean, sharp edges, but our frisbee is blurred by its motion and the images are grainy in dim light. It also searches over 5 numbers per ellipse (centre x and y, two axes, angle), which is slow. Instead we fit an ellipse to the blob's outline with `cv2.fitEllipse`, which is fast and tolerates a blurry outline. |
| **Ready-made background subtractors** (OpenCV's MOG2, KNN) | They use the same idea with more machinery (see [MOG2](#mog2-a-candidate-for-the-shadow-problem) below). They have more settings and are harder to explain step by step. With its default settings, MOG2 did clearly worse on our clips: 94% recall / 99% precision at 720p and 73% / 32% at 480p, against 100 / 100 and 93 / 93 for our version ([review](docs/da_review_2026-12-17_background_update.md)). Its shadow marking may still help, so it will be tried at the shadow test. |
| **Deep learning** | Outside the project's scope (classical computer vision only), and would need thousands of labelled images. |

Colour (all three channels) is used instead of grey brightness because the red
frisbee and the red brick have almost the same brightness but different colours
([review](docs/da_review_2026-12-16_data.md)).

## Folders

```text
frisbee_vision/
├── record.sh          # step 1: starts the camera and records all the clips
├── view.sh            # watch a recorded clip
├── bag_to_frames.py   # step 2: clip -> numbered PNG images + timestamps, check lost frames
├── label_frames.py    # step 3: mark the frisbee by hand, saved in labels/
├── detect.py          # step 4: the detector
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

**Current results (pilot clips, 17 Dec 2026):**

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

**What the detector cannot handle yet**

- **Shadows and other moving things.** The detector keeps only the biggest blob that differs from the background. If a shadow (of the frisbee, the thrower or anyone else) or a person in view makes a bigger blob than the frisbee, that is reported instead. This happened with the pillar shadow at 480p, and in brighter light shadows get darker, so this will get worse.
- **Low contrast.** The frisbee is found only where its colour differs from what is behind it. In front of a similar colour (the dark wall at 480p) it can disappear.
- **Blobs that break apart.** When parts of the disc are faint, its blob can split into pieces. Only the biggest piece is kept, so the ellipse is too small or wrongly shaped.
- **Cut-off discs.** `fitEllipse` always returns an ellipse, even for half a disc. Near the image edge, detections are flagged *partial*: their shape is wrong and their centre lies inward. The flag misses some cut-off discs (about 25% on clips it was not tuned on).
- **A still camera and an empty start.** The camera must not move, and nothing may move in view during the first second of each clip, when the empty scene is learned.
- **Slow or hovering objects.** The background slowly takes in anything that stays still (time constant 0.25 s). A frisbee that slows down or hovers in place would gradually fade from the detections.

**What has not been tested yet**

- **Tuned and tested on the same clips.** All scores come from the same 10 clips the method was developed on. Most settings measure themselves (threshold, background), but some choices, such as the edge margin, were made while looking at these clips. A fair test needs new clips.
- **One pilot session.** One room, dim light, one red frisbee, throws at about 1.5–2 m. The camera settings (exposure 10 ms to match 50 Hz mains lighting, gain 96) were chosen by hand for this room.
- **Unmatched throws.** The 720p and 480p throws were different throws, so the two modes cannot be compared fairly yet.
- **Few frames.** Each mode has only a few hundred frisbee frames, so the scores are uncertain by several percent (see the ranges printed by `evaluate.py`).
- **One person's hand marks.** The marks come from one person; most were filled in by the tool between every 5th frame and then checked by eye. Frames where the frisbee touches the image edge are not scored.

**What it does not do yet**

- 2D only: no depth, no 3D position.
- One camera.
- No tracking: each frame is handled on its own.
- No disc orientation: the ellipse's angle has not been checked against reality.
- Not real-time: it runs on saved images, and its speed has not been measured.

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
2. **New recording session:** better light, everyone still for the first 2 seconds, and matched throws in both camera modes.
3. **Tracking:** link detections across frames into a flight path.
4. **Later stages:** disc orientation from the ellipse, depth, multiple cameras, real time.
