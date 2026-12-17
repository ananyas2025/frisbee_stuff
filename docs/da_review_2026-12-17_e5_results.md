# Devil's advocate review 5: first detector results, and 30 vs 60 fps (17 Dec 2026)

An independent reviewer re-ran the detector, which reproduced the E5 numbers exactly,
and ran controlled experiments to find out *why* 720p30 scored better than 480p60.

## Verdict

- **The E5 numbers are correct.** No counting bug was found.
- **720p30 did score better on these throws:** 5 of 5 clips pass against 2 of 5. But **neither resolution nor frame rate causes it:**
  - 720p footage shrunk to 480p size, or even to 640×360, still gets 100% recall (with the same threshold as 480p);
  - 480p footage cut to 30 fps scores the same as at 60 fps, and misses the same frames.
- **The cause is the throws.** Three of the five 480p throws were further away and faster (disc about 47 px wide) and crossed the dark left wall and the white pillar. They hold 70% of the 480p frames and score 86%. The two near 480p throws score 97%, like 720p.
- **So detection accuracy can't decide the frame rate.** Decide on catching grounds (Part 3), which favour 60 fps.

## Problems found in the evaluation

| # | Problem | Fix |
|---|---|---|
| 1 | **The 60 frames that set the background and threshold are a frame count, not a time:** 2 s at 30 fps but only 1 s at 60 fps. Using 2 s at 60 fps raised one clip's threshold from 19.2 to 27.6 and cut its recall from 90% to 65%. | Make the learning window a fixed time, and print the threshold for every clip |
| 2 | **Not every number in the success definition is computed:** longest gap, 90th-percentile error and error direction are missing. 480p has gaps of 5–6 frames; 720p at most 1 | Add them to evaluate.py |
| 3 | **The two modes were scored on different throws** (far versus near) | Record matched throws in both modes |
| 4 | **Half-visible frames were marked differently:** at 720p, 7 were marked "no frisbee" (skipped); at 480p, 14 were boxed and judged (4 missed). The success definition says to ignore them | Skip frames whose box touches the image edge. 480p then scores 90.4% recall |
| 5 | **Small samples:** frames from one throw aren't independent; there are really only 5 throws per mode | Report confidence intervals; per-clip PASS/FAIL is mostly noise |

**95% confidence intervals:**

| Pooled | Recall | Precision | False alarms |
|---|---|---|---|
| 720p30 | 99.0% [94.5–99.8] | 99.0% [94.5–99.8] | 0 in 411 empty frames |
| 480p60 | 89.2% [84.5–92.7] | 94.3% [90.3–96.7] | 2 in 1,171 |

480p's intervals include the targets, so its result is **"not yet decided" rather than "fail"**.

**Smaller points:**
- **False alarms right after warm-up:** in the reviewer's lower-threshold runs (the shrunk 720p frames), the only false alarms came 1–3 frames after the learning window.
- **The 2 false alarms in 480p approach_01** are tiny blobs at the right edge, probably the thrower's hand.
- **The 480p "truth" is mostly interpolated:** 98% of the tool's guesses were accepted unchanged, against 70% at 720p. Small centre-error differences between the modes don't mean much.

## Why 720p30 scored better: experiments

| Experiment | Recall | Precision |
|---|---|---|
| 720p30 as recorded | 99.0% | 99.0% |
| 720p shrunk to 848×480, threshold 19.2 | 100% | 97.1% |
| 720p shrunk to 640×360 (disc 40–61 px), threshold 19.2 | 100% | 98.0% |
| 720p shrunk to 848×480, automatic threshold (15.9–18.6) | 91.9% | 88.3% |
| 480p60 as recorded | 89.2% | 94.3% |
| 480p cut to 30 fps (every second frame) | 88.4–91.9% | 93.4–95.3% |
| 480p near throws only / far throws only | 97.0% / 86.0% | |

**Where the 24 missed 480p frames come from:** the dark left wall 10, the shadow on the pillar 6,
half-visible edge frames 4, entry frames slightly off 4.

**A warning for the brighter room:** when the threshold is lower (cleaner image), the
disc's **shadow on the floor** can become a bigger blob than the disc. In shrunk 720p frames,
the shadow (1,445 px, uniformly about 20% darker) beat the disc (719 px). Better light
lowers the threshold, so **shadows will get worse, not better**. A shadow test is
needed before relying on better light. This reverses the earlier assumption.

## Part 3: 30 vs 60 fps for catching

| | 1280×720 at 30 fps | 848×480 at 60 fps |
|---|---|---|
| Detection on equal throws | same | same |
| Frisbee positions per throw | 16–27 | 32–54 |
| Time between frames | 33 ms | **17 ms** |
| Flight time until 5 detections are in | 133 ms | **67 ms**: earlier prediction |
| Jump between frames at 5.5 m/s | 18 cm (0.6 disc widths) | **9 cm (0.3)**: easier to follow |
| Motion blur (same 10 ms exposure) | 5.5 cm | 5.5 cm |
| Size of one pixel at the disc | **0.27–0.40 cm** | 0.37 cm near, 0.73 cm far |
| Detection time per frame (one CPU core) | 17.6 ms (53% of a core) | 7.3 ms (44%) |
| Dropped frames | 0.88% (a drop leaves a 67 ms hole) | **0.14%** |
| Depth camera at the same size and rate (not checked) | limited to 30 fps | its usual mode, up to 90 fps |
| Far throws, judging the disc's tilt from its shape | **better** (more pixels) | worse |

**Recommendation:**
- Record the next, well-lit session at **848×480, 60 fps** as the main mode.
- Also record a small **matched set**: the same throws, alternating between both modes, from the same spot and distances. This settles the question properly.

**What would change this:**
- matched throws show 480p losing more than 5 points of recall;
- the disc looks smaller than about 35 px at the real catching distance;
- the disc's tilt turns out to be essential for catching;
- the robot's computer can't keep up with 60 fps.

## Limitations

- Only 10 throws, from one session and one camera position.
- Shrinking 720p frames doesn't exactly reproduce the camera's own 480p image, which is about 13% noisier.
- Speed estimates assume a 27 cm disc.
- The depth-camera mode limits were not checked.
