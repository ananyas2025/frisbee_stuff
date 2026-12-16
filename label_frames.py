"""Mark the frisbee by hand, frame by frame, to measure the detector against.

Usage:
    python3 label_frames.py 720p30_side_01 91 120     # mark frames 91 to 120

You draw a box around the frisbee in every 5th frame. The tool then guesses
the box in the frames between and you check each guess. The boxes are saved
in labels/<clip>.csv. Frames outside the range count as "no frisbee".
"""
import os
import sys

import cv2

WINDOW = "Mark the frisbee"


def mark_frame(image):
    """Show one image and let the user drag a box around the frisbee.

    Returns the box as (x, y, width, height) in pixels, where (x, y) is its
    top-left corner, or None if the user pressed c (no frisbee in this frame).
    """
    x, y, width, height = cv2.selectROI(WINDOW, image, showCrosshair=True)
    if width == 0 or height == 0:      # c pressed, or no box drawn
        return None
    return (x, y, width, height)


def fill_in(box_a, box_b, fraction):
    """Guess the box in a frame between two marked frames.

    fraction says how far along we are: 0 = at box_a, 1 = at box_b.
    Each of the four numbers moves in a straight line from box_a to box_b.
    """
    return tuple(round(a + (b - a) * fraction) for a, b in zip(box_a, box_b))


def review_frame(image, guess):
    """Show a guessed box in green; the user accepts it, draws it again,
    or says there is no frisbee. Returns the final box, or None.
    """
    shown = image.copy()                       # draw on a copy, not on the frame
    x, y, width, height = guess
    cv2.rectangle(shown, (x, y), (x + width, y + height), (0, 255, 0), 1)
    cv2.putText(shown, "Enter = box is right, d = draw again, c = no frisbee",
                (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    while True:
        cv2.imshow(WINDOW, shown)
        key = cv2.waitKey(0) & 0xFF            # wait for a key press
        if key in (10, 13):                    # Enter
            return guess
        if key == ord("d"):
            return mark_frame(image)
        if key == ord("c"):
            return None


def label_clip(name, first, last, step=5):
    """Mark the frisbee in frames first to last of a clip, and save the boxes
    in labels/<name>.csv (one line per frame; empty box = no frisbee).
    """
    folder = os.path.join("/mnt/usb/frisbee_frames", name)
    images = {number: cv2.imread(os.path.join(folder, f"{number:04d}.png"))
              for number in range(first, last + 1)}

    # 1. The user draws a box in every step-th frame, and in the last one.
    key_frames = list(range(first, last, step)) + [last]
    boxes = {}
    for number in key_frames:
        print(f"Frame {number}: drag a box, then Enter (c = no frisbee)")
        boxes[number] = mark_frame(images[number])

    # 2. Fill in the frames between, and let the user check each guess.
    for a, b in zip(key_frames, key_frames[1:]):        # neighbouring key frames
        for number in range(a + 1, b):
            print(f"Frame {number}: check the green box")
            if boxes[a] is None or boxes[b] is None:     # nothing to guess from
                boxes[number] = mark_frame(images[number])
            else:
                guess = fill_in(boxes[a], boxes[b], (number - a) / (b - a))
                boxes[number] = review_frame(images[number], guess)
    cv2.destroyAllWindows()

    # 3. Save: one line per frame.
    os.makedirs("labels", exist_ok=True)
    with open(os.path.join("labels", f"{name}.csv"), "w") as csv_file:
        csv_file.write("frame,x,y,width,height\n")
        for number in range(first, last + 1):
            box = boxes[number]
            if box is None:
                csv_file.write(f"{number},,,,\n")
            else:
                x, y, width, height = box
                csv_file.write(f"{number},{x},{y},{width},{height}\n")


if __name__ == "__main__":
    name = sys.argv[1]
    first = int(sys.argv[2])
    last = int(sys.argv[3])

    if os.path.exists(os.path.join("labels", f"{name}.csv")):
        print(f"labels/{name}.csv already exists. Delete it first to mark this clip again.")
        sys.exit(1)

    label_clip(name, first, last)
    print(f"Saved in labels/{name}.csv")
