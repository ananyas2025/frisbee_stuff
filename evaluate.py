"""Score the detector against the hand-marked boxes (see docs/success_definition.md).

Usage:
    python3 evaluate.py                  # every labelled clip
    python3 evaluate.py 720p30_side_01   # one clip
"""
import csv
import os
import sys

import numpy as np

from detect import detect_clip


def read_labels(name):
    """Read labels/<name>.csv.

    Returns a dictionary: frame number -> (centre_x, centre_y, D), where D is the
    frisbee's width in the image (longer side of the box), or None for "no frisbee".
    """
    labels = {}
    with open(os.path.join("labels", f"{name}.csv")) as csv_file:
        for row in csv.DictReader(csv_file):
            number = int(row["frame"])
            if row["width"] == "":
                labels[number] = None
            else:
                x, y, width, height = (int(row[key]) for key in ("x", "y", "width", "height"))
                labels[number] = (x + width / 2, y + height / 2, max(width, height))
    return labels


def evaluate(name):
    """Run the detector on one clip and compare every frame with the hand marks.

    Counts, following the success definition:
      correct      frisbee visible, detected centre within 0.25 x D of the mark
      missed       frisbee visible, but nothing detected (or too far off)
      wrong        detected too far off (counts as missed AND as a false detection)
      false_alarm  a detection in a frame without a frisbee
    Frames within 3 of the marked range, and frames marked "no frisbee" inside it,
    are not judged (part of the frisbee may be in view there).
    Returns the counts, the number of empty frames, and the centre errors (as fractions of D).
    """
    found = detect_clip(name)
    labels = read_labels(name)
    first, last = min(labels), max(labels)

    correct = missed = wrong = false_alarm = empty = 0
    errors = []
    for number, ellipse in found.items():
        if first - 3 <= number <= last + 3:            # during the flight
            label = labels.get(number)
            if label is None:
                continue                               # not judged
            if ellipse is None:
                missed += 1
                continue
            (x, y), axes, angle = ellipse
            centre_x, centre_y, D = label
            error = np.hypot(x - centre_x, y - centre_y) / D   # distance, as a fraction of D
            if error <= 0.25:
                correct += 1
                errors.append(error)
            else:
                missed += 1
                wrong += 1
        else:                                          # frisbee-free frame
            empty += 1
            if ellipse is not None:
                false_alarm += 1
    return correct, missed, wrong, false_alarm, empty, errors


def report(title, correct, missed, wrong, false_alarm, empty, errors):
    """Print one line of scores, with the targets from the success definition."""
    recall = 100 * correct / (correct + missed)
    precision = 100 * correct / max(1, correct + wrong + false_alarm)
    alarms = 100 * false_alarm / max(1, empty)
    error = 100 * np.median(errors) if errors else float("nan")
    passed = recall >= 90 and precision >= 95 and alarms <= 1 and error <= 10
    print(f"{title:20s} recall {recall:5.1f}%  precision {precision:5.1f}%  "
          f"false alarms {alarms:4.1f}/100  centre error {error:4.1f}% of D  "
          f"{'PASS' if passed else 'fail'}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        names = [sys.argv[1]]
    else:
        names = sorted(f[:-4] for f in os.listdir("labels"))

    print("Targets: recall >= 90%, precision >= 95%, false alarms <= 1/100, centre error <= 10% of D")
    totals = {}                                         # added up per resolution
    for name in names:
        result = evaluate(name)
        report(name, *result)
        total = totals.setdefault(name[:6], [0, 0, 0, 0, 0, []])
        for i in range(5):
            total[i] += result[i]
        total[5] += result[5]
    for resolution, total in totals.items():
        report(f"ALL {resolution}", *total)
