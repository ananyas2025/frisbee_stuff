# Next steps

## Roadmap

1. **Shadow test:** stop shadows from being picked instead of the frisbee. One option to try is OpenCV's MOG2 with its shadow marking switched on (see the MOG2 section below).
2. **New recording session:** better light, everyone still for the first 2 seconds, and matched throws in both camera modes. Compare methods A and B again on these new clips, which neither was tuned on, with all settings fixed beforehand and each method's threshold margin chosen fairly. Suggested: throws at three speeds (about 2, 5 and 8 m/s), with an empty and a busy first second, plus throws straight at the camera. A combination of the two methods, as in Collins et al. (2000), is a further option. Main camera mode: 60 fps.
3. **2D cleanup tracking** in each camera: predict where the frisbee should be from its last positions, accept only nearby blobs (rejecting shadows and stray blobs), bridge single missed frames, and give partial detections less weight.
4. **3D position**, from D455 depth or several cameras: test which is more accurate on real throws.
5. **Orientation:** check the ellipse's angle against the disc's real tilt.
6. **3D tracker with a physics model** (a frisbee's spin and tilt create lift), predicting the catch point.
7. **Real time**, connected to the arm.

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

## Later stages (not started)

Multi-camera setup, use of depth, 3D position, physics-based flight model
(gravity, drag, lift), interception point, arm control.
