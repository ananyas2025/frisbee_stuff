# Project brief

## Goal

Build a robot system that catches a flying frisbee. The work is split into
three parts:

1. **Detection and tracking:** find the frisbee in camera images over time.
2. **3D trajectory estimation and prediction:** work out where it is in 3D and
   where it will go, using physics.
3. **Interception:** move a robot arm to catch it.

This repository currently covers part 1 only.

## Current scope

- One Intel RealSense D455 camera, fixed in place.
- RGB images only. Depth is recorded for later but not used.
- Classical computer vision (no neural networks), so every step can be
  inspected and explained.
- Work on recorded clips first; run live on the camera later.

## Proposed detection pipeline

```text
RGB frames
  -> three-frame differencing   (which pixels moved?)
  -> clean the motion mask       (remove specks, join gaps)
  -> find contours               (outlines of moving regions)
  -> fit ellipses                (a tilted disc looks like an ellipse)
  -> reject implausible shapes   (size, shape, fit quality)
  -> frisbee position (x, y) in the image
  -> 2D tracking over time
```

Why an ellipse: a frisbee is a circular disc. Seen at an angle, a circle looks
like an ellipse with five parameters: centre (x0, y0), the two half-axes
(a, b), and rotation angle φ.

## Operating assumptions

- The camera does not move.
- The background is mostly still.
- Only one frisbee is in the air at a time.
- Lighting is bright and steady.

## Open questions to settle with the RA

- What counts as "reliable"? For example: frisbee found in at least X% of the
  frames where it is visible, with its centre within Y pixels.
- Which camera position is closest to the eventual catching setup?

## Later stages (not started)

Multi-camera setup, use of depth, 3D position, physics-based flight model
(gravity, drag, lift), interception point, arm control.
