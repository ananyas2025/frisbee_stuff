"""Score the detector against the hand-marked boxes (see docs/success_definition.md).

Usage:
    python3 evaluate.py                  # every labelled clip, plus the empty clips
    python3 evaluate.py 720p30_side_01   # one clip
"""
import csv
import math
import os
import sys

import numpy as np

from detect import detect_clip, frames_per_second, load_frame


def read_labels(name):
    """Read labels/<name>.csv.

    Returns a dictionary: frame number -> box (x, y, width, height), or None for
    "no frisbee".
    """
    labels = {}
    with open(os.path.join("labels", f"{name}.csv")) as csv_file:
        for row in csv.DictReader(csv_file):
            if row["width"] == "":
                labels[int(row["frame"])] = None
            else:
                labels[int(row["frame"])] = tuple(int(row[key]) for key in ("x", "y", "width", "height"))
    return labels


def evaluate(name, detector=detect_clip):
    """Run the detector on one clip and compare every frame with the hand marks.

    detector: the function that finds the frisbee in a whole clip (normally
    detect_clip from detect.py; another detector can be passed in to compare).

    Counts, following the success definition:
      correct      frisbee visible, detected centre within 0.25 x D of the mark
      missed       frisbee visible, but nothing detected (or too far off)
      wrong        detected too far off (counts as missed AND as a false detection)
      false_alarm  a detection in a frame without a frisbee
    Not judged: frames marked "no frisbee" inside the flight, frames whose box
    is within 5 px of the image edge (frisbee partly out of view), and frames within 3 of
    the marked range (part of the frisbee may be in view there).
    A clip without labels (an empty clip) counts as frisbee-free throughout.
    Returns a dictionary with the counts, the errors and the longest gap.
    """
    folder = os.path.join("/mnt/usb/frisbee_frames", name)
    image_height, image_width = load_frame(folder, 0).shape[:2]
    fps = frames_per_second(folder)
    found = detector(name)
    labels = read_labels(name) if os.path.exists(os.path.join("labels", f"{name}.csv")) else {}
    first, last = (min(labels), max(labels)) if labels else (-10, -10)   # no labels: no flight

    result = {"correct": 0, "missed": 0, "wrong": 0, "false_alarm": 0, "empty": 0,
              "errors": [], "gap": 0}
    run = 0                                            # frisbee frames missed in a row
    for number, detection in found.items():
        if first - 3 <= number <= last + 3:            # during the flight
            box = labels.get(number)
            if box is None:
                continue                               # not judged
            x, y, width, height = box
            if x <= 5 or y <= 5 or x + width >= image_width - 5 or y + height >= image_height - 5:
                continue                               # cut off by the image edge: not judged
            D = max(width, height)                     # frisbee width in the image
            error = None
            if detection is not None:
                (centre_x, centre_y), axes, angle = detection[0]
                error_x = (centre_x - (x + width / 2)) / D   # as fractions of D
                error_y = (centre_y - (y + height / 2)) / D
                error = math.hypot(error_x, error_y)
            if error is not None and error <= 0.25:
                result["correct"] += 1
                result["errors"].append((error_x, error_y))
                run = 0
            else:
                result["missed"] += 1
                if error is not None:
                    result["wrong"] += 1
                run += 1
                result["gap"] = max(result["gap"], run / fps)      # in seconds
        else:                                          # frisbee-free frame
            result["empty"] += 1
            if detection is not None:
                result["false_alarm"] += 1
    return result


def likely_range(successes, total):
    """The range a percentage probably lies in (95% confidence), given how few
    frames it was measured on: the standard Wilson interval.
    """
    z = 1.96
    p = successes / total
    centre = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return 100 * (centre - half), 100 * (centre + half)


def report(title, result, show_range=False):
    """Print the scores, with the targets from the success definition."""
    correct = result["correct"]
    judged = correct + result["missed"]
    detections = correct + result["wrong"] + result["false_alarm"]
    recall = 100 * correct / judged
    precision = 100 * correct / max(1, detections)
    alarms = 100 * result["false_alarm"] / max(1, result["empty"])
    errors = np.array(result["errors"]).reshape(-1, 2)
    distance = 100 * np.hypot(errors[:, 0], errors[:, 1])
    passed = (recall >= 90 and precision >= 95 and alarms <= 1
              and np.median(distance) <= 10 and result["gap"] <= 0.1)

    print(f"{title}  {'PASS' if passed else 'fail'}")
    print(f"   recall {recall:.1f}%   precision {precision:.1f}%   "
          f"false alarms {alarms:.1f} per 100 empty frames   "
          f"longest gap {1000 * result['gap']:.0f} ms")
    print(f"   centre error: median {np.median(distance):.1f}% of D, 90% within "
          f"{np.percentile(distance, 90):.1f}%, average offset "
          f"x {100 * errors[:, 0].mean():+.1f}%, y {100 * errors[:, 1].mean():+.1f}%")
    if show_range:
        low, high = likely_range(correct, judged)
        print(f"   recall probably between {low:.1f}% and {high:.1f}%", end="")
        low, high = likely_range(correct, max(1, detections))
        print(f", precision between {low:.1f}% and {high:.1f}%")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        names = [sys.argv[1]]
    else:
        names = sorted(f[:-4] for f in os.listdir("labels"))
        names += sorted(f for f in os.listdir("/mnt/usb/frisbee_frames") if "_empty_" in f)

    totals = {}                                        # added up per resolution
    results = []
    for name in names:
        result = evaluate(name)
        results.append((name, result))
        total = totals.setdefault(name[:6], {key: 0 for key in result} | {"errors": []})
        for key in ("correct", "missed", "wrong", "false_alarm", "empty"):
            total[key] += result[key]
        total["errors"] += result["errors"]
        total["gap"] = max(total["gap"], result["gap"])

    print()
    print("Targets: recall >= 90%, precision >= 95%, false alarms <= 1 per 100, "
          "median centre error <= 10% of D, longest gap <= 100 ms")
    for name, result in results:
        if result["correct"] + result["missed"] == 0:      # empty clip: only false alarms count
            print(f"{name}: {result['false_alarm']} false alarms in {result['empty']} empty frames")
        else:
            report(name, result)
    for resolution, total in totals.items():
        report(f"ALL {resolution}", total, show_range=True)
