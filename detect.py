"""Find the frisbee in each frame of a clip, without assuming its colour.

Idea: learn what the empty scene looks like, then look for pixels whose colour
differs from it. Works for any frisbee that looks different from what is behind it.

Usage:
    python3 detect.py 720p30_side_01
"""
import os
import sys

import cv2
import numpy as np


def make_background(images):
    """Make an "empty scene" picture from images that have no frisbee in them.

    Each image is blurred slightly to smooth out the grain. Then, for every
    pixel, we take the middle value (median) of what it showed in all the images,
    so anything that appeared in only a few of them is ignored.
    Returns a float32 image (decimal numbers, so it can be updated smoothly later).
    """
    blurred = [cv2.GaussianBlur(image, (5, 5), 0) for image in images]
    stack = np.stack(blurred)                      # shape: images x height x width x 3
    return np.median(stack, axis=0).astype(np.float32)


if __name__ == "__main__":
    name = sys.argv[1]
    folder = os.path.join("/mnt/usb/frisbee_frames", name)
    images = [cv2.imread(os.path.join(folder, f"{number:04d}.png")) for number in range(60)]

    background = make_background(images)

    os.makedirs("results", exist_ok=True)
    path = os.path.join("results", f"{name}_background.png")
    cv2.imwrite(path, background.astype(np.uint8))   # back to whole numbers to save it
    print(f"Background made from {len(images)} frames, saved in {path}")
