# Devil's advocate review 7: background subtraction (A) vs three-frame differencing (B) (17 Dec 2026)

**Method.** This review follows the ARS deep-research steps (github.com/Imbad0202/academic-research-skills): it argues against both
methods and against the comparison itself. Every claim is either measured on our 12 clips or comes from a source that was read (see the References).
- Both methods were re-run once per clip on frames held in memory (A; B with gaps 1–6; plus a "causal" B, see Q5), and every frame's result was saved.
- Paired tests, a bootstrap over clips and leave-one-clip-out were computed from those saved results.
- A threshold-margin and update-time sweep was run at 480p.
- Small crops (image | difference | mask) were made of every frame where the methods disagree, and looked at.
- The scratch files were deleted afterwards.
- **No method is preferred.** Each question gets its own verdict.

## Verdict table

| # | Question | Verdict |
|---|---|---|
| 1 | Is the comparison fair? | **Not fully.** The shared threshold margin (×1.25) was built for A and costs B about 7 recall points at 480p. The best gap was picked on the test clips, which flatters B by about 3 points. Both methods were tuned on the clips they are scored on. |
| 2 | Is the A–B difference real? | **Gap 1 is clearly worse at 480p** (p < 10⁻²⁶). A vs B gap 3 at 480p is **not established** (p = 0.057, clip bootstrap −1.6 to +9.3 points). At 720p the two can't be told apart (both 85/85). |
| 3 | Why does each fail? | Most misses (16 of 30 frames) are **shared**: a faint, edge-on disc on the dark brick wall, the disc's own shadow on the pillar, and clutter at entry. B loses faint frames first because its threshold is about 10% higher. |
| 4 | Gap vs speed | B needs the disc to move **≥ about 0.5 of its own length** over the gap, not 1 D. Past that point a larger gap gains nothing. A gap measured in seconds carries over between frame rates but depends on throw speed. |
| 5 | Latency for catching | B as written waits **50 ms** (480p, gap 3) or **67 ms** (720p, gap 2), i.e. 5–13% of the visible flight. A "causal" B (past frames only, as in Collins et al.) has no wait and lost 3 points (not significant). A has no wait. |
| 6 | Robustness beyond these clips | **Untested for both.** By reasoning: B is weaker on slow or stopping discs, A on scenes that change (people, lights, shifted camera). Both are fooled by moving shadows. |
| 7 | Centre accuracy, bias, shape | **About equal on centre** (median 3.4–5.1% of D, average offset ≤ 2% of D for both). **A's ellipse shape is slightly better** (box overlap IoU 0.72 vs 0.67 at 480p). |
| 8 | Computing cost | **A is cheaper:** 6.7 vs 12.5 ms per frame at 480p, and 16.4 vs 29.7 ms at 720p (one core). Both run in real time. |
| 9 | Literature | Classic systems **combine** the two (Collins et al. 2000). Single-method reviews list exactly the weaknesses we see. |
| 10 | Experiment that best separates them | Throws at controlled speeds (slow / medium / fast) × an empty vs a busy first second, at 480p60. Details in Q10. |

## Corrections to the numbers measured before this review

- **The earlier numbers are correct.** All of them were reproduced exactly: A, B with gaps 1–4, per clip, the Wilson ranges, the longest gaps, and the median errors.
- **"The Wilson ranges overlap" does not show there is no difference.** The two methods were scored on the same frames, so a paired test is needed. It gives p = 0.057 for A vs B gap 3 (borderline; Q2).
- **B's threshold is not the same number as A's.** The rule is the same, but the result differs: B's threshold is 21.0–21.3 at 480p (A: 18.8–19.5) and 23.2–23.7 at 720p (A: 21.5–21.8). B compares two noisy frames, while A compares with a smooth 60-frame median.
- **"Gap 3 is best" is not established.** Gap 2 vs gap 3: p = 0.33. Gap 3 vs gap 4: p = 0.55.
- **720p has only 85 judged frames.** With 0 misses, the true miss rate could still be up to about 3.5% ("rule of three"). The 720p comparison has hit its ceiling.
- **B's speed is now measured** (Q8).
- **B's last `gap` frames per clip:** none of them is judged. They cannot produce a false alarm (18 of 1,459 frisbee-free frames at 480p, gap 3). The effect is negligible.

## Evidence

### Q1. Fairness

**Settings tuned on these same clips:**
- **A:** the update time of 0.25 s (chosen from 7 rates on the two side_01 clips, DA review 4) and the 1 s learning window (changed after E5's results).
- **B:** the gap (picked from 4 using all the clips).
- **Shared, but developed while building A:** the 5×5 blur, the 99.9th percentile, the ×1.25 margin, the 3×3 opening, the minimum area and the biggest-blob rule.
- **Neither follows the fairness rule** in success_definition.md ("tune on some clips, report on others").

**The margin sweep at 480p** (all 480p clips pooled; recall / precision / false alarms in 1,459 frisbee-free frames):

| Margin | A (update 0.25 s) | B, gap 3 |
|---|---|---|
| ×1.0 | 95.6 / 75.0 / 57 | **93.6 / 96.0 / 0** (longest gap 67 ms: meets every target) |
| ×1.1 | 93.6 / 90.1 / 12 | 90.7 / 96.4 / 0 |
| ×1.25 (used) | 90.7 / 94.9 / 2 | 86.8 / 96.7 / 0 |
| ×1.5 | 83.3 / 96.0 / 0 | 77.5 / 95.2 / 0 |

- **Compared at equal false alarms (about 0), B gap 3 finds as many frames as A, or more.**
- **Compared at equal recall (93.6%), B's precision is 96.0% and A's is 90.1%.**
- This table is itself tuned on the test clips. It shows that **the ranking depends on a setting built for A**, not that B is better.
- **A's update time matters as much:** 0.125 s gives 88.2 / 92.8 / 1; 0.5 s gives 91.2 / 81.9 / 34. A's 0.25 s is a sweet spot found on these clips.
- **Choosing the gap fairly:** choose B's gap on 4 clips and score the fifth (repeated for each clip). This gives **83.8%** recall at 480p (in-sample 86.8%) and 97.6% at 720p.

### Q2. Is the difference real? (paired per frame, McNemar test; bootstrap over the 5 clips per mode)

| 480p, 204 judged frames | A right, B wrong | B right, A wrong | p | A − B recall, clip bootstrap 95% |
|---|---|---|---|---|
| B gap 1 | 112 | 5 | 2×10⁻²⁷ | +52.7 (+40.2 to +66.5) |
| B gap 2 | 19 | 6 | 0.015 | +6.4 (+0.5 to +12.8) |
| B gap 3 | 11 | 3 | **0.057** | +3.9 (**−1.6** to +9.3) |
| B gap 4 | 12 | 1 | 0.003 | +5.4 (+1.8 to +8.0) |

- **720p:** A vs gap 1: 2 frames to 0 (p = 0.5). Every other gap agrees with A on every frame.
- **The overall picture:** A is ahead of every B setting at the ×1.25 margin. The gap to the best B is small and borderline, and it reverses at margin ×1.0 (Q1).
- **The sample is small:** 5 throws per mode, and frames from the same throw are not independent. The bootstrap over clips is the more honest of the two tests.

### Q3. Where and why each fails (480p, A vs B gap 3; crops inspected)

| Cause | Frames | Both wrong | Only B wrong | Only A wrong |
|---|---|---|---|---|
| Dark red brick at the left exit; the disc is edge-on and only 14–19 px tall | side_01 223–232, side_03 223–231 | 10 | 9 | 0 |
| The disc's own shadow on the white pillar is a bigger blob than the disc | tilt_01 188–193 | 4 | 0 | 2 |
| Entry at the right edge, in front of the door and its paper signs | approach_01 227–228, side_01 184, side_03 184–185 | 2 | 2 | 1 |

- **Dark wall:** the difference is barely above the threshold, and the mask breaks into slivers that the opening removes. B's higher threshold and its noisy reference frames lose these frames first.
  - Per-pixel thresholds would not help: the noise in front of the dark wall is not lower (99.9th percentile 16.8, against 15.4 for the whole image).
- **720p, B gap 1** (approach_01 frames 100–101, entering on the right): the disc moved only 0.5–0.6 D, so it overlaps itself in the next frame. Its mask becomes thin fragments against the dark door. Gap 2 fixes both frames.
- **Seen only in A:** a faint after-image trails behind the disc in A's difference image (the background takes in a little of the passing disc). It stayed below the threshold here. B leaves no after-image.

### Q4. Gap vs speed

**How far the disc moves per frame,** measured from the labels (median per clip, in units of D):
- **480p:** 0.27–0.36 D;
- **720p:** 0.50–0.66 D.

Distance cancels out: both the jump and D shrink with distance. So the jump in units of D ≈ v / (fps × 0.27 m). This puts the throws at about **4–6 m/s in both modes**.

**What B needs.** Call s the shift of the disc over the gap, divided by the disc's length along its direction of motion. B's frame-level success at 480p, pooled over gaps 1–6:

| s | below 0.5 | 0.5–0.8 | 0.8–1.0 | 1.0–1.2 | 1.2–1.5 | above 1.5 |
|---|---|---|---|---|---|---|
| B correct | **42%** | 87% | 86% | 83% | 88% | 89% |

- At 720p, B is 96–100% correct even when s < 0.5: the disc is bigger and has more contrast.
- **The rule:** B needs **s ≥ about 0.5, not 1 D**. Above that, the misses are the contrast and shadow causes from Q3.
- **Gap in seconds:** gap ≥ 0.135 / v seconds (5 m/s → 27 ms, i.e. 2 frames at 60 fps and 1 at 30 fps).
- **Seconds carry over between frame rates; frames don't.** But both depend on the throw speed, so slow throws break any fixed gap.
- **Slow throws:** at 2 m/s, B needs gap ≥ 68 ms.
- **Discs that barely move sideways in the image** (head-on approach, slowing at the catch, the very start of flight): **B fails at any gap.**
- **A** loses a disc that has stopped too, but only after about 0.3 s. This is an estimate: the difference fades as e^(−t / 0.25 s), starting from about 3× the threshold.
- **Larger gaps can hurt:** tilt_01 drops from 92% to 82% between gap 3 and gap 4. The cause was not inspected.

### Q5. Latency

**B (as written)** must wait for frame t + gap before it can decide about frame t:

| Mode | Gap | Wait | Share of a 0.5–1.0 s flight | Distance the disc flies meanwhile at 5 m/s |
|---|---|---|---|---|
| 720p | 1 | 33 ms | 3–7% | about 17 cm |
| 720p | 2 | 67 ms | 7–13% | about 33 cm (1.2 D) |
| 480p | 3 | 50 ms | 5–10% | about 25 cm |

- **A** decides as soon as frame t arrives. Its computing time is also shorter (Q8).
- **The causal variant** (Collins et al.'s form: compare frame t with t − g and t − 2g) needs no future frame. It was measured here on all clips:
  - 480p: gap 3 and gap 4: 83.8% recall; gap 2: 82.4%. Fairly chosen gap (leave-one-clip-out): 82.8%. False alarms: 1–2.
  - 720p: gaps 2–4: 100%.
  - Against the symmetric gap 3 it loses 9 frames and gains 3 (p = 0.15).

### Q6. Robustness beyond these clips (reasoning; **speculative** unless marked measured)

- **The disc's own moving shadow:** both methods see it, because it moves. **Measured:** 4 shared failures on tilt_01. Better light lowers the threshold, so shadows get worse (DA review 5).
- **Static or slow shadows and lighting drift:**
  - B ignores them, because hardly anything changes within 50 ms.
  - A follows them after about 0.25 s. A sudden light switch would cause A false alarms for about 0.5 s.
  - **Measured:** empty clips gave 0 false alarms for both. A had 2 at the right edge in approach_01 (probably the hand, DA review 5); B had 0.
- **People in view during the first second:**
  - A: if someone stands still, they become part of the median background. When they leave, a "hole" appears, the false alarm Collins et al. describe (lasting about 0.25–0.5 s here).
  - B: someone moving in the first second raises B's noise threshold. Someone standing still is invisible to B.
- **Camera vibration:** both get false edges. B sees only the shake within the gap, while A sees the full offset until it catches up. This probably favours B.
- **Thrower's arm, several moving objects:** both keep the biggest blob, so both can pick the wrong one. A also keeps showing objects that stopped less than about 0.3 s ago.
- **Slow, hovering or caught disc:** B loses it immediately; A after about 0.3 s (Q4).

### Q7. Centre accuracy, bias, shape (correct frames only)

| | median / 90th pct error (% of D) | average offset along motion | box IoU median (share ≥ 0.5) | major / minor axis ÷ box |
|---|---|---|---|---|
| 480p A | 3.5 / 12.3 | +0.4% D | 0.72 (82%) | 0.95 / 0.70 |
| 480p B gap 3 | 3.4 / 15.5 | −0.9% D | 0.67 (75%) | 0.92 / 0.68 |
| 720p A | 5.1 / 12.0 | −0.8% D | 0.74 (92%) | 0.95 / 0.76 |
| 720p B gap 2 | 5.0 / 11.9 | −1.2% D | 0.71 (88%) | 0.93 / 0.73 |

- **Neither method has a meaningful bias.** success_definition.md worries that frame differencing puts the centre "between" the old and new positions. That doesn't happen with the min-of-both version.
- **B's ellipses are a little smaller,** because B trims the parts that overlap the disc's other positions.
- **B gap 1's shape is poor:** box IoU 0.54 at 480p.

### Q8. Computing cost

How it was measured: one core (`cv2.setNumThreads(1)`), frames already in memory, every frame of side_01.

| | 480p (budget 16.7 ms per frame) | 720p (budget 33.3 ms per frame) |
|---|---|---|
| A | 6.7 ms (40% of a core) | 16.4 ms (49%) |
| B gap 3, as written | 12.5 ms (75%) | 29.7 ms (89%) |
| B, each blurred frame computed only once | 10.1 ms (61%) | 24.6 ms (74%) |

- **Why B is slower:** as written, it blurs four images per frame (A blurs two).
- **Memory:** B keeps 2 × gap + 1 frames; A keeps one background image.

### Q9. Literature

- **Collins et al. 2000** (VSAM final report; text read from the PDF, section 3.1.1, pp. 11–13):
  - Frame differencing is "very adaptive to dynamic environments, but generally does a poor job of extracting all relevant feature pixels". Background subtraction "provides the most complete feature data, but is extremely sensitive to dynamic scene changes".
  - Their hybrid uses three-frame differencing on frames **t, t−1 and t−2** (causal) to find "legitimate motion". Then adaptive background subtraction fills in the whole object inside that region.
  - The background is updated only at non-moving pixels.
  - It was "the primary algorithm used by the majority" of their camera units.
- **Piccardi 2004** (the author's tutorial slides of the review, read; the SMC paper itself was not opened):
  - Frame difference "evidently works only in particular conditions of objects' speed and frame rate" and is "very sensitive to the threshold".
  - The running-average learning rate is "typically 0.05".
  - "Selectivity": don't update foreground pixels.
- **Stauffer & Grimson 1999** (CVPR; text read): simple averaging "is not robust to scenes with many moving objects particularly if they move slowly". "1/α" defines the time constant.
- **Kameda & Minoh (1996), three successive frames: not verified.** No copy was found.

### Q10. The one experiment that best separates them

The current clips contain **neither method's main weakness**: no slow discs (B's) and no busy start (A's).

**Proposal:** 24 side throws at 480p60, from one spot, across the dark wall and the pillar:
- **speed:** 3 speeds (slow lob about 2 m/s, medium about 5, fast about 8), measured with floor marks;
- **start:** 2 conditions: an empty first second, or the thrower walking through the view during the first second;
- **4 throws per combination.**
- **Add 4 head-on approach throws.**

**Measure:**
- recall plotted against s (Q4);
- false alarms, and how long any "hole" lasts;
- a paired McNemar test within each combination.

**Sample size:** about 360 judged frames (about 8 far throws) give 80% power to detect a 4-point difference with the current disagreement rate. Clustering by throw roughly doubles that.

**Fix all settings, including each method's margin, before recording.**

## Recommendations (ranked)

1. **Report A vs B at 480p as "not separable on these clips".** Show the margin sweep (Q1), because the ranking flips with a setting built for A. Expected effect: an honest statement in place of a 4-point difference that may not be real.
2. **Give each method its own margin, chosen on clips it is not scored on, or compare at equal false-alarm rates.** Expected effect: B gap 3 could gain up to about 7 recall points at 480p (in-sample, 86.8 → 93.6) with 0 false alarms.
3. **Run the Q10 session, with test clips that nobody tunes on.** It is the only way to resolve Q2 and Q6.
4. **If B stays, use the causal form.** It saves 50–67 ms for about −3 points (not significant).
5. **Try the Collins hybrid** (B finds the region, A fills in the shape). It targets B's thin masks and A's after-images. Effect untested.
6. **Handle shadows for both:** use a "darker but same colour" test, or keep the blob nearest the predicted path instead of the biggest. Expected effect: the 4 shared tilt_01 misses.
7. **Set B's gap from the expected speed** (gap ≥ 0.135 / v seconds). A fixed gap in frames is a poor choice.

## Limitations

- **Small sample:** 10 throws from one session, all at about 4–6 m/s.
- **The 720p comparison has hit its ceiling** (both 85 of 85).
- **The 480p labels are mostly filled in automatically** between hand-marked frames, so the measured displacement is smoothed.
- **The margin and update sweeps are in-sample.**
- **Not verified:** Kameda & Minoh; the Piccardi paper itself (only the slides); every robustness claim marked speculative in Q6; the cause of gap 4's drop on tilt_01.

## References (how verified)

- Collins, Lipton, Kanade et al. (2000). A System for Video Surveillance and Monitoring. CMU-RI-TR-00-12. PDF from ri.cmu.edu; text extracted and read.
- Piccardi (2004). Background subtraction techniques: a review. IEEE SMC. Author's tutorial slides (UTS, Apr 2004) read; paper not opened.
- Stauffer, Grimson (1999). Adaptive background mixture models for real-time tracking. CVPR. PDF text read.
- Kameda, Minoh (1996). A human motion estimation method using 3-successive video frames. **Not found; unverified.**
