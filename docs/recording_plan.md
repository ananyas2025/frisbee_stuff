# Recording plan

What to record, and how, so the clips are useful for developing and testing
the detector.

## Before the session

**Disk space.** One second of RGB + depth is roughly 120–140 MB. Check free
space with `df -h ~`. If there is less than about 20 GB free, plug in an
external drive and store `data/` there.

**USB 3.** The camera must be on a USB 3 port, otherwise high frame rates are
not available. With the camera plugged in, run:

```bash
source /opt/ros/jazzy/setup.bash
rs-enumerate-devices | grep -i usb
```

It should say 3.x.

**Available colour modes.** List the modes your camera actually supports:

```bash
rs-enumerate-devices -c | grep -i color
```

Look for a 60 fps mode (for example `848x480 ... 60`). If there is no 848×480
at 60, use `640x480` at 60.

## Lighting check: indoors or outdoors?

Many mains-powered lights pulse 100 times a second (50 Hz mains) or 120 times
a second (60 Hz). With the short exposure we need to avoid blur, each frame
catches the light at a different brightness, and frame differencing then sees
"motion" everywhere. Changing the exposure cannot fix this without bringing
back motion blur; the fix is the lights.

1. **Phone test (no code):** film the lab's ceiling lights in slow-motion
   mode. If they visibly pulse, they flicker.
2. **Camera test:** the pilot's `empty` clip. Once it is converted to images,
   we print each frame's average brightness. A regular up-and-down pattern
   means flicker.
3. **Decide:**
   - No flicker → record indoors in the lab (preferred: the robot will be
     indoors, and indoor lighting can be controlled).
   - Flicker → switch off the flickering lights and use daylight from windows,
     or one or two flicker-free LED video lights.
   - Neither possible, or the room is too small for the frisbee to fly across the view →
     record the pilot outdoors: shade or an overcast day (no hard shadows),
     no wind, a plain still background such as a building wall, sun behind
     the camera.

Write the lighting used in the experiment log.

**Result in the lab (16 Dec 2026):** the lights flicker. At 5 ms exposure the
whole image changed by about 12 grey levels from frame to frame, in a
repeating three-frame pattern (50 Hz mains, 30 fps). At 10 ms exposure the
change dropped to about 0.1 grey levels. 10 ms is now the fixed setting.
Flicker-free lighting would allow shorter exposures (less blur) later.

## Camera settings, and why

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
the grain in every clip (`measure_threshold`, see the
[walkthrough](walkthrough.md#measure_thresholdimages-background)). So:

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

## Camera setup (same for the whole session)

- Put the camera on a tripod. Do not touch it during the session.
- Mount the camera **higher than the flight path, tilted down about 20–30°**.
  A frisbee flying flat and seen from its own height looks like a thin sliver,
  which gives a poor ellipse; seen from slightly above, it looks like a proper
  ellipse.
- Point it at a plain, uncluttered background. Nothing else should move:
  no fans, screens, curtains, or people walking behind.
- The person running the laptop stays out of view.
- Use a frisbee colour that contrasts with the background (e.g. a bright
  frisbee against a darker wall).
- Make the scene bright, ideally with daylight or steady lights.
- **Auto-exposure is off; exposure is fixed at 10 ms, gain at 96.**
  `record.sh` sets this (`EXPOSURE=100`, in units of 0.1 ms).
  Why 10 ms: the lab lights flicker (see the lighting check), and 10 ms is
  exactly one flicker cycle, so every frame gets the same brightness. The
  cost is motion blur: at 5 m/s the frisbee smears by about 5 cm (about 18%
  of its width). Do not change these between clips. Look at the live image
  with `ros2 run rqt_image_view rqt_image_view` (topic
  `/camera/camera/color/image_raw`).
- Write the setup in [experiment_log.md](experiment_log.md): camera height,
  distance to where the frisbee flies, exposure, gain. Take a phone photo of
  the setup.

**Safety:** never throw at the camera or laptop. Have a second person throw
while you run the recording.

## How to record each clip

- **One throw per clip.**
- Run `./record.sh` (see the [README](../README.md)). Before each clip it waits
  for Enter, counts down, says **THROW NOW**, and stops the clip 3.5 s later.
- Close `rqt_image_view` while recording: an extra viewer adds load and can
  cause lost frames.
- The first seconds (no frisbee) are important: they show the empty
  background, which the detector compares later frames against.
- Name clips as `<mode>_<type>_<number>`, for example `720p30_side_01`.
- After each clip, add a line to the experiment log.

## Session 1: pilot (compare two camera modes)

Record only this session for now. Its results decide the lighting, camera
position, exposure and camera mode for session 2.

**Exact commands: see the [README](../README.md).**

The **thrower stands just outside the edge of the view** and throws the
frisbee into it, so the frisbee is the only thing moving. (Clips with the
thrower in view come in session 2.)

Record this short list **twice**: once at 1280×720, 30 fps (`720p30`), and once
at the 60 fps mode (`480p60`).

| # | Clip type (`type`) | What happens | Why |
|---|---|---|---|
| 1 | `empty` | Nothing in view, 5 s | Shows sensor noise and light flicker in the motion mask |
| 2–4 | `side` | Frisbee flies **across** the view, left to right, about 1.5–2 m from the camera, normal speed (up to about 5 m/s), roughly flat | The easy case: the main development clips |
| 5 | `tilt` | Same as above, but thrown with the disc clearly tilted | Ellipse shape and angle |
| 6 | `approach` | Thrown at about 30–45° **towards** the camera side (someone catches it well before the camera) | The hard case that matters for catching |

That is about 6 clips × 4 s per mode, roughly 3 GB per mode.

After the pilot, we compare the two modes on: blur, how far the frisbee moves
between frames, how many frames it is visible for, and dropped frames. Then
pick one mode for session 2.

## Session 2

Being planned; not recorded yet.
