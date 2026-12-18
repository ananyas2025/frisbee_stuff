# Results

## Method A: background subtraction

**Results** (5 throw clips + 1 empty clip per mode, 17 Dec 2026):

| | Recall | Precision | False alarms per 100 empty frames | Median centre error | Verdict |
|---|---|---|---|---|---|
| 720p30 | 100% | 100% | 0 | 5.1% of D | PASS |
| 480p60 | 90.7% | 94.9% | 0.1 | 3.5% of D | borderline |

The empty clips gave no false alarms (0 of 142 frames at 720p, 0 of 288 at 480p).
The failures below can be seen in the [demo videos](../README.md#demo-videos).
The remaining 480p failures:

- a frisbee shadow on a white pillar, picked because it was the bigger blob;
- a disc almost invisible against a dark wall;
- small blobs at the image edge.

The difference between the modes comes from the throws, not from resolution or
frame rate: three of the 480p throws were faster, further away, and passed the
dark wall and the pillar.

For method B (three-frame differencing) and a comparison of the two methods, see
[detection_methods.md](detection_methods.md#performance-pilot-clips-5-throws--1-empty-clip-per-mode).

## Speed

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
