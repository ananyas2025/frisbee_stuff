# frisbee_vision

Classical computer vision for detecting and tracking a flying frisbee with one
Intel RealSense D455 camera. This is the first part of a larger project in which
a robot arm catches the frisbee.

Current scope: **one camera, RGB images only, 2D detection.** Depth is recorded
but not used yet.

## Folders

```text
frisbee_vision/
├── record.sh      # one command: starts the camera and records all the clips
├── view.sh        # one command: watch a recorded clip in slow motion
├── recordings/    # one folder per clip (not in git: too large)
└── docs/          # project brief, recording plan, experiment log, review
```

## Requirements

- Ubuntu 24.04 with ROS 2 Jazzy
- RealSense ROS driver: `sudo apt install ros-jazzy-realsense2-camera`
- OpenCV and NumPy for Python: `sudo apt install python3-opencv python3-numpy`

## Record

Plug in the camera, then:

```bash
cd ~/frisbee_vision
./record.sh
```

That is all. The script starts the camera and goes through 12 clips: the 6
below at 30 fps (`720p30`), then the same 6 at 60 fps (`480p60`). For each clip:

1. It shows the clip name. Get ready, then press **Enter**.
2. It counts **2... 1... THROW NOW**. Throw on "THROW NOW".
3. It stops by itself 3.5 seconds later.
4. Press **Enter** to keep the clip, or **r** to record it again.

| # | Clip | What to do |
|---|---|---|
| 1 | `empty_01` | Nothing: keep everyone out of view |
| 2 | `side_01` | Throw across the view, left to right, 1.5–2 m from the camera, flat |
| 3 | `side_02` | Same again |
| 4 | `side_03` | Same again |
| 5 | `tilt_01` | Across the view, but with the disc clearly tilted |
| 6 | `approach_01` | Thrown 30–45° towards the camera side; catch it well before the camera |

The thrower stands just outside the view. Do not move the camera or change the
lights during a set.

- Stop at any time with **q** (at the prompt) or **Ctrl+C**. Run `./record.sh`
  again later and it carries on with the clips that are missing.
- Record only one set: `./record.sh 720p30` or `./record.sh 480p60`.
- Settings (exposure, gain, clip list) are at the top of `record.sh`.
- Close any other camera viewer first: the script starts the camera itself.

Each clip is a folder like `recordings/720p30_side_01/` holding a ROS bag
(MCAP format): colour images, depth images aligned to them, camera details and
per-frame metadata (frame number, exposure, gain). About 0.6 GB per clip.

## Watch a clip

```bash
./view.sh 720p30_side_01
```

Plays the clip at quarter speed, on repeat. For normal speed add `1`
(`./view.sh 720p30_side_01 1`); any number works, e.g. `0.5` for half speed. Close the window to stop. Run
`./view.sh` with no name to list the clips. (The camera must be off.)

## USB stick

The laptop has little free disk space, and the stick is too slow to record
onto directly. So `record.sh` records to `recordings/` and, at the end of each
set, copies the clips to `/mnt/usb/frisbee_recordings/` if the stick is open
there. It deletes a laptop copy only after checking that the USB copy is
identical. `view.sh` finds clips in either place.

Open the stick (once after each restart or replug):

```bash
lsblk                                                 # find the stick, e.g. sda1
sudo mkdir -p /mnt/usb
sudo mount -o uid=1000,gid=1000 /dev/sda1 /mnt/usb
```

Before unplugging it: `sudo umount /mnt/usb`.

## Next steps — *planned*

1. Turn a clip into images.
2. Detect the frisbee.

See [docs/recording_plan.md](docs/recording_plan.md) for the full recording plan.
