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

## Current results

**Method A (pilot clips, 17 Dec 2026).** For method B, see
[docs/detection_methods.md](docs/detection_methods.md).

| | Recall (≥ 90%) | Precision (≥ 95%) | False alarms (≤ 1/100) | Centre error (≤ 10% of width) | |
|---|---|---|---|---|---|
| 720p30, 5 throws + 1 empty clip | 100% | 100% | 0 | 5.1% | PASS |
| 480p60, 5 throws + 1 empty clip | 90.7% | 94.9% | 0.1 | 3.5% | not yet |

Details, speed and limitations: [docs/results.md](docs/results.md).

## Demo videos

Method A (background subtraction) on the pilot clips. Each shows the frisbee's flight
plus half a second before and after, at quarter speed. The previews below are small
looping GIFs; the full-quality MP4 videos are in [`demos/`](demos/) (GitHub does not
play MP4 files from a repository, so download them and open them in a video player or
a web browser).

| Preview | What it shows |
|---|---|
| ![720p30_side_01](demos/previews/720p30_side_01.gif) | **720p30_side_01:** a throw across the view at 30 fps, found in every frame. [MP4](demos/720p30_side_01.mp4) |
| ![720p30_tilt_01](demos/previews/720p30_tilt_01.gif) | **720p30_tilt_01:** a tilted disc, with yellow (partial) ellipses as it enters at the right edge and leaves at the bottom. [MP4](demos/720p30_tilt_01.mp4) |
| ![480p60_side_01](demos/previews/480p60_side_01.gif) | **480p60_side_01:** a 60 fps throw that passes the dark wall, where some frames are missed. [MP4](demos/480p60_side_01.mp4) |
| ![480p60_tilt_01](demos/previews/480p60_tilt_01.gif) | **480p60_tilt_01:** the main failure. The frisbee's shadow on the white pillar is picked instead of the frisbee (frames 188–193). [MP4](demos/480p60_tilt_01.mp4) |
| ![480p60_approach_01](demos/previews/480p60_approach_01.gif) | **480p60_approach_01:** a throw towards the camera side, with a few wrong detections at the right edge. [MP4](demos/480p60_approach_01.mp4) |

**What the colours mean** (also written at the bottom of every frame):

- **Green box:** the frisbee as marked by hand, the right answer.
- **Red ellipse:** what the detector found. An ellipse on the green box is a correct
  detection, an ellipse somewhere else is a wrong one, and a green box with no ellipse
  is a missed frame.
- **Yellow ellipse:** a detection that reaches the image edge (*partial*). The frisbee is
  partly out of view, so the ellipse's shape is unreliable and its centre lies slightly
  inward of the true centre.

To make these videos again, or for another clip, see [See the detections](#5-score-the-detector) below.

## Documents

Suggested reading order:

| # | Document | What it covers |
|---|---|---|
| 1 | [summary_v1.md](docs/summary_v1.md) | **One-page summary of detector version 1: start here** |
| 2 | [project_brief.md](docs/project_brief.md) | The project, its goals and the original plan |
| 3 | [recording_plan.md](docs/recording_plan.md) | How the clips are recorded, and why the camera settings |
| 4 | [success_definition.md](docs/success_definition.md) | What counts as a correct detection, and why |
| 5 | [walkthrough.md](docs/walkthrough.md) | Every script and function explained |
| 6 | [detection_methods.md](docs/detection_methods.md) | The two detection methods compared, and other methods considered |
| 7 | [results.md](docs/results.md) | Results, speed and limitations |
| 8 | [next_steps.md](docs/next_steps.md) | What comes next, including the shadow test |
| | [experiment_log.md](docs/experiment_log.md) | Setup notes per recording session |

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
├── make_gifs.py       # small GIF previews of the demo videos, for this README
├── labels/            # hand-marked frisbee boxes, one CSV per clip
├── demos/             # short demo videos of the detector (MP4), previews/ has GIF versions
├── docs/              # documents (see Documents above)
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

Prints one line per detection: frame, centre, ellipse axes and angle. Every function
is explained in the [walkthrough](docs/walkthrough.md).

**Method B, three-frame differencing:**

```bash
python3 three_frame.py     # scores gaps of 1 to 4 frames on all clips, about 6 minutes
```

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

**See the detections:**

```bash
python3 show_detections.py 720p30_side_01        # plays in a window at quarter speed
python3 show_detections.py 720p30_side_01 save   # saves the whole clip: /mnt/usb/frisbee_demo/720p30_side_01.mp4
python3 show_detections.py 720p30_side_01 demo   # saves a short demo for GitHub: demos/720p30_side_01.mp4
python3 make_gifs.py                             # small GIF previews of all demos: demos/previews/*.gif
```

In the window: space = pause, q = quit. A `demo` video keeps only the frisbee's
flight plus half a second before and after (`DEMO_MARGIN`), so it stays small. All
videos are saved as H.264, which plays in web browsers and on GitHub. The colours
are explained under [Demo videos](#demo-videos) above.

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
