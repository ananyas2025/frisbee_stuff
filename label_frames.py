"""Mark the frisbee by hand, frame by frame, to measure the detector against.

Usage:
    python3 label_frames.py 720p30_side_01 100     # mark frame 100 of this clip
"""
import os
import sys

import cv2

WINDOW = "Drag a box around the frisbee. Enter = save, c = no frisbee"


def mark_frame(image):
    """Show one image and let the user drag a box around the frisbee.

    Returns the box as (x, y, width, height) in pixels, where (x, y) is its
    top-left corner, or None if the user pressed c (no frisbee in this frame).
    """
    x, y, width, height = cv2.selectROI(WINDOW, image, showCrosshair=True)
    if width == 0 or height == 0:      # c pressed, or no box drawn
        return None
    return (x, y, width, height)


if __name__ == "__main__":
    name = sys.argv[1]
    number = int(sys.argv[2])
    path = os.path.join("/mnt/usb/frisbee_frames", name, f"{number:04d}.png")

    image = cv2.imread(path)
    box = mark_frame(image)
    cv2.destroyAllWindows()

    if box is None:
        print("No frisbee marked.")
    else:
        x, y, width, height = box
        print(f"Box: top-left ({x}, {y}), {width} x {height} px")
        print(f"Centre: ({x + width / 2:.1f}, {y + height / 2:.1f}), frisbee width D = {max(width, height)} px")
