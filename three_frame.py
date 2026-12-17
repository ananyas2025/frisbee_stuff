"""Experiment: three-frame differencing, scored the same way as our detector.

Instead of comparing each frame with a learned empty scene, compare it with the
frame `gap` frames before and the frame `gap` frames after. Only pixels that
changed in BOTH comparisons are kept: that is where the frisbee is now.

Usage:
    python3 three_frame.py     # score gaps of 1 to 4 frames on all clips
"""
import os

import numpy as np

from detect import (LEARN_SECONDS, MIN_AREA, colour_difference, find_frisbee,
                    frames_per_second, load_frame, smooth)
from evaluate import evaluate, report


def three_frame_difference(before, current, after):
    """How much each pixel of `current` differs from BOTH `before` and `after`.

    Where the frisbee is now, the pixel differs from both other frames. Where it
    only was before (or only will be after), the pixel differs from just one of
    them. Taking the smaller of the two differences keeps only the first kind.
    """
    before = smooth(before).astype(np.float32)
    after = smooth(after).astype(np.float32)
    return np.minimum(colour_difference(current, before), colour_difference(current, after))


def detect_clip_three_frame(name, gap):
    """Like detect_clip in detect.py, but with three-frame differencing.

    The threshold is measured the same way: from the noise in the first second
    (no frisbee), 1.25 x the value that 99.9% of the noise stays below.
    Returns a dictionary: frame number -> (ellipse, partial) or None.
    """
    folder = os.path.join("/mnt/usb/frisbee_frames", name)
    count = len([f for f in os.listdir(folder) if f.endswith(".png")])
    learn = round(LEARN_SECONDS * frames_per_second(folder))

    first = [load_frame(folder, number) for number in range(learn)]
    noise = [three_frame_difference(first[n - gap], first[n], first[n + gap]).ravel()
             for n in range(gap, learn - gap)]
    threshold = 1.25 * np.percentile(np.concatenate(noise), 99.9)
    height, width = first[0].shape[:2]
    min_area = MIN_AREA * width * height

    frames = {}                                     # only the frames still needed
    found = {}
    for number in range(learn, count):              # same frames as detect_clip
        if number + gap >= count:
            found[number] = None                    # no frame after it: cannot decide
            continue
        for n in (number - gap, number, number + gap):
            if n not in frames:
                frames[n] = load_frame(folder, n)
        frames.pop(number - gap - 1, None)          # no longer needed
        difference = three_frame_difference(frames[number - gap], frames[number], frames[number + gap])
        found[number] = find_frisbee(difference, threshold, min_area)
    return found


if __name__ == "__main__":
    names = sorted(f[:-4] for f in os.listdir("labels"))
    names += sorted(f for f in os.listdir("/mnt/usb/frisbee_frames") if "_empty_" in f)

    for gap in (1, 2, 3, 4):
        totals = {}                                 # added up per resolution
        for name in names:
            result = evaluate(name, lambda clip: detect_clip_three_frame(clip, gap))
            total = totals.setdefault(name[:6], {key: 0 for key in result} | {"errors": []})
            for key in ("correct", "missed", "wrong", "false_alarm", "empty"):
                total[key] += result[key]
            total["errors"] += result["errors"]
            total["gap"] = max(total["gap"], result["gap"])
        print()
        for resolution, total in totals.items():
            report(f"three-frame, gap {gap} frames: {resolution}", total, show_range=True)
