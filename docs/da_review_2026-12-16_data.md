# Devil's advocate review 2: pilot data and B1–B3 (16 Dec 2026)

An independent reviewer measured the 12 pilot clips and reviewed the code so far
(record.sh, bag_to_frames.py B1–B3). All numbers below are measured; physical
speeds assume a 27 cm disc. Recommendations are opinion.

## Verdict

- **Grainy noise is real but easy to remove.** A 5×5 blur before differencing removes almost all of it.
- **The real problem is brightness, not colour.** The red disc is about as bright as much of the scene. Motion detection on grey images finds only 10–40% of the disc.
- **Red frisbee on red brick is not a problem for this camera.** To the camera the brick is dark orange-brown, not red. A "redness" score separates the disc from every background.
- **The pilot data is good enough to start detection.** No clip needs re-recording.

## 1. Grainy footage (measured on the empty clips)

| | 720p30 | 480p60 |
|---|---|---|
| Typical noise per pixel (grey levels, std over time) | 5.2 | 3.1 |
| Pixels changing by > 15 between frames, raw | 5.5% | 0.5% |
| Same after 5×5 Gaussian blur | 0.03% | 0% |
| False "moving" blobs per frame (threshold 15), raw / blurred + opening | 22,779 / 1.5 | 1,750 / 0 |
| Light flicker (frame brightness changes) | 0.1 grey levels | 0.1 grey levels |

The noise is fine-grained, changing pixel by pixel; it doesn't come in blotches. That's why a small blur
removes it. Flicker is gone, which confirms the 10 ms exposure fix worked.

![Noise: frame, difference, raw threshold, blurred threshold](images/noise_blur.jpg)

*Top left: the scene. Top right: the difference between two frames, brightened 8×, all of it noise.
Bottom left: pixels changing by more than 15 (raw). Bottom right: the same after a 5×5 blur, almost nothing left.*

## 2. Dim lighting

- **Brightness:** the scene averages 34 out of 255, and 71% of pixels are below 40. The disc's own brightness drops to about 45–50 on the dark left side.
- **Blur:** the disc smears by 13–20 px at 720p (disc 72–92 px wide), about 20% of its width, and up to about 33 px in approach_01.
- **Speed:** measured throw speeds are about 5–6 m/s.

## 3. Red frisbee against red brick

| | Value |
|---|---|
| Grey contrast, disc vs background | +35 on bright brick, about 0 on pillar/door/dark brick, −26 on door |
| Frames where the disc is nearly invisible in grey | 30–50% (720p), 47–86% (480p) |
| Disc pixels found by grey motion detection | 720p: 25–40%; 480p: 7–12% |
| **Redness R − max(G, B)**: disc / brick / door | median 53 / at most 14 / at most 12 |
| Redness > 25 (after blur + opening): false blobs in empty clips | 0 (720p), 1 tiny in 347 frames (480p) |
| Redness > 25: disc found in visible frames | 96–100% |

"Redness" here is the red value minus the larger of green and blue. It's high only for
truly red things. HSV hue/saturation works less well: it is unreliable on dark pixels.

![Disc on brick, pillar and door: colour, grey, saturation, redness](images/frisbee_colour_channels.png)

*Each row is the disc over a different background. In grey (2nd column) it nearly disappears
over the pillar and door; in redness (last column) it is the only bright thing every time.*

## 4. Clip timing

The frisbee is visible for about 0.5–1 s per clip, with 90–230 empty frames before it.
This is good: the empty frames give a clean background. No throw starts at frame 0.

| Clip | Frisbee visible (frames) | Empty before | Notes |
|---|---|---|---|
| 720p30_side_01 | 91–120 | 91 | |
| 720p30_side_02 | 101–120 | 101 | |
| 720p30_side_03 | 98–114 | 97 | fewest frames |
| 720p30_tilt_01 | 109–127 | 108 | |
| 720p30_approach_01 | 100–119 | 99 | heavy blur: hard case |
| 480p60_side_01 | 182–235 | 182 | |
| 480p60_side_02 | 214–247 | 214 | |
| 480p60_side_03 | 182–233 | 182 | |
| 480p60_tilt_01 | 167–217 | 167 | barely tilted |
| 480p60_approach_01 | 226–257 | 226 | |

(The frisbee flies right to left in the image.)

## Concerns

**Critical**
- **C1. Motion detection on grey images alone (the original plan) will miss or break up the disc in a third or more of frames.**
  - Recommendation: add the redness mask as a second cue.
  - Always blur 5×5 before differencing.
  - Compare frames 2 apart (720p) or 3 apart (480p) instead of neighbours, because the disc moves less than one width per frame.

**Major**
- **M1. Stale first frame (bug in B1, fixed).** In 3 clips the first image was left over from the previous clip, 18–24 s older. Fix: `read_color_frames` now drops it.
- **M2. Backups.**
  - The code is not on GitHub yet: the push failed on login.
  - The raw clips exist only on the USB stick.
- **M3. Still no success metric or labelling plan** (open since review 1), and the experiment log is empty (camera height, distance, photo).
- **M4. The door gets brighter by up to 16–18 grey levels during some clips.** A fixed background image will slowly go wrong. Prefer comparing frames a few apart, or a background that keeps updating.

**Minor**
- `timestamps.csv` has no camera frame-number column.
- `check_frames` would count a frame as lost if only its metadata message were missing; this didn't happen in these clips.
- Each clip's PNGs take about 250 MB.

## What to do next

1. **Backups:** push to GitHub, and make a second copy of the raw clips.
2. **Success metric:** agree it with the RA, then mark the disc centre by hand in 720p30_side_01 and 480p60_side_01 (the visible frame ranges above save time).
3. **Build two simple detectors and compare them on those marks:**
   - (a) blur, then frame difference (frames 2–3 apart), threshold about 15, clean up;
   - (b) blur, then redness > 25, clean up, largest blob, ellipse.

   Then try combining them.
4. **Before the big recording session:**
   - Add light: it lowers the gain, the noise and the blur risk.
   - Keep the red disc.
   - Close the door or keep it out of view.
   - Fill in the experiment log.
   - Decide 30 vs 60 fps only after step 3: 480p has less noise and more frames; 720p has a bigger disc and better grey contrast.
