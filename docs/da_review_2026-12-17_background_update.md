# Devil's advocate review 4: the updating background (17 Dec 2026)

**Questions:**
1. Why does the door "brighten"?
2. Is updating the background by 5% per frame too little to matter?
3. Is the updating background overfitting to these recordings?
4. Is the door a general problem or specific to these clips?

**Method (ARS deep-research steps):**
- measured brightness in 11 regions of all 12 clips over time;
- checked the camera settings in every clip;
- tested 7 update rates, tuning on the two side_01 clips and scoring on the other clips;
- searched the background-subtraction literature, grading the sources.

## Answers

### 1. The door isn't brightening: a person's shadow moves across it

![A head-and-shoulders shadow sweeps across the door](images/door_shadow.jpg)

*Top: the door at 0, 0.42, 0.58, 0.75 and 5 s into 480p60_empty_01 (brightened 3×).
Bottom: the change since the first frame (blue = darker). A head-and-shoulders shaped
shadow moves from the left door leaf to the right one and stays there.*

- **When:** in every 480p clip except side_01, a dark patch sweeps across the door in the first 0.4–1.5 s and then stays. The right leaf loses up to 30–40% of its light; the left leaf gets 10–17% brighter.
- **It's lighting, not an object:** dark wood and white paper signs lose the same *fraction* of their light, and all three colours change equally.
- **It's local:** the rest of the scene (wall, pillar, floor, ceiling light) changes by less than 0.5 grey levels.
- **It's not the camera:** exposure, gain, white balance and gamma were identical in every frame of every clip, and the sensor drifted by only 1.5 grey levels over the whole session.
- **At 720p,** the same change happens between clips rather than inside them.
- **Most likely cause:** the person throwing (or recording) walks or stands between a lamp behind the camera and the door. That the shadow is a shadow is certain. Whose shadow it is was inferred from its head-and-shoulders shape; the lamp itself is out of view.
- **To check in the lab:** watch the door while someone walks to the throwing spot.

### 2. 5% per frame is not slow, it's fast

Updating by a fraction α per frame means the background takes on about two-thirds
of any lasting change within 1/α frames:

| Rate α | Two-thirds updated after | at 30 fps | at 60 fps |
|---|---|---|---|
| 0.01 | 100 frames | 3.3 s | 1.7 s |
| 0.02 | 50 frames | 1.65 s | 0.83 s |
| **0.05** | **20 frames** | **0.65 s** | **0.33 s** |
| 0.1 | 10 frames | 0.32 s | 0.16 s |
| 0.2 | 4.5 frames | 0.15 s | 0.08 s |

The same α means a different speed at a different frame rate. It is clearer to choose
a **time** (about 0.2–0.3 s) and work out α from the frame rate.

**It makes a large difference.** Scores on the clips *not* used for tuning, given as
recall / precision / false alarms per 100 empty frames:

| Background | 720p (threshold 25) | 480p (threshold 18–20) |
|---|---|---|
| Fixed (α = 0) | 100 / 91 / 1.6 | 32 / 5 / 80 |
| α = 0.02 | 100 / 100 / 0 | 94 / 51 / 11.5 |
| **α = 0.05** | **100 / 100 / 0** | **93 / 91 / 0.6** |
| **α = 0.1** | **100 / 100 / 0** | **93 / 93 / 0.2** |
| α = 0.2 | 99 / 99 / 0 | 81 / 82 / 0.1 |
| OpenCV MOG2 (default settings) | 94 / 99 / 0 | 73 / 32 / 18 |

- **The good range is broad,** not a knife-edge. At 720p, anything from 0.02 to 0.2 works. At 480p, 0.05–0.1 works best. Both correspond to about 0.15–0.35 s.
- **Too fast eats the frisbee.** At 0.2 the disc starts blending into the background and 480p recall drops to 81%.
- **The fixed background is the fragile option:** at 480p no threshold works with it.
- **480p is still just short of the 95% precision target.** That's from slightly mislocated detections, not false alarms.

### 3. Not overfitting: updating the background is a standard step

| Source | What it says |
|---|---|
| Toyama et al. 1999, *Wallflower* (ICCV) | Lists gradual and sudden lighting change as standard problems; principle: the background "must adapt to both sudden and gradual changes" |
| Stauffer & Grimson 1999 (CVPR) | Every pixel's model adapts with a learning rate; "1/α defines the time constant" |
| Piccardi 2004, review (IEEE SMC) | Running average: α is "a trade-off between stability and quick update"; tutorial slides: "typically 0.05" |
| Goyette et al. 2014, CDnet benchmark | "Shadows cast by moving objects" is a standard test category |
| Bouwmans & Garcia-Garcia 2019 | Background maintenance (updating) is one of the four standard steps of background subtraction |

What **would** be overfitting:
- **Masking out the door.** This fixes only this room.
- **Choosing the threshold on one clip.** This review showed it: neither side_01 clip contains the shadow, so a threshold chosen on them alone gave 33–80 false alarms per 100 frames elsewhere with a fixed background.

### 4. Both specific and general

- **The specific part:** this particular shadow comes from how the clips were recorded. At 480p, the first 60 frames used for the background are exactly the second in which the person is still moving.
- **The general part:** people moving, shadows, lights switching and daylight are normal in a robot lab, so a fixed background will keep failing there.
- **The evidence:** every single false alarm of the fixed background was in the door area (148 of 148 at 720p, 1,065 of 1,065 at 480p).

## Decision

1. **Keep the updating background.** It's standard, not overfitting.
2. **Set it as a time, not a percentage.** About 0.25 s, so α ≈ 0.1 at 30 fps and 0.05–0.1 at 60 fps. Then one setting works for both frame rates.
3. **Later, if needed:** don't update the pixels where the frisbee is detected ("selective update", a standard trick). This protects a disc that flies straight at the camera from being absorbed. Not tested yet.
4. **Recording procedure:** start the background only once nobody is moving, and improve the lighting.

## Limitations

- **Small sample:** 12 clips of 6 s each, from one session.
- **Shadow source:** inferred from the shadow's shape; the lamp itself is out of view.
- **Development clips have no shadow:** this pushes the tuned threshold too low.
- **Sources not opened:** Wren et al. 1997, the Zivkovic papers and CDnet 2014 were not read directly.

## References

- Toyama, Krumm, Brumitt, Meyers (1999). Wallflower: Principles and Practice of Background Maintenance. ICCV, 255–261.
- Stauffer, Grimson (1999). Adaptive Background Mixture Models for Real-Time Tracking. CVPR.
- Piccardi (2004). Background Subtraction Techniques: A Review. IEEE Int. Conf. Systems, Man and Cybernetics.
- Goyette, Jodoin, Porikli, Konrad, Ishwar (2014). A Novel Video Dataset for Change Detection Benchmarking. IEEE Trans. Image Processing.
- Bouwmans, Garcia-Garcia (2019). Background Subtraction in Real Applications: Challenges, Current Models and Future Directions. arXiv:1901.03577.
- OpenCV 4.x source, bgfg_gaussmix2.cpp (MOG2, after Zivkovic 2004/2006).
