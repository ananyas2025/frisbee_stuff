"""Find the frisbee in each frame of a clip, without assuming its colour.

Idea: learn what the empty scene looks like, then look for pixels whose colour
differs from it. Works for any frisbee that looks different from what is behind it.

Usage:
    python3 detect.py 720p30_side_01
"""
import csv
import os
import sys

import cv2
import numpy as np

UPDATE_SECONDS = 0.25   # how fast the background follows slow changes (see update_background)


def smooth(image):
    """Blur an image slightly (5x5 pixels) to smooth out the camera's grain.
    Every image is smoothed the same way before it is compared with the background.
    """
    return cv2.GaussianBlur(image, (5, 5), 0)


def make_background(images):
    """Make an "empty scene" picture from images that have no frisbee in them.

    For every pixel, we take the middle value (median) of what it showed in all
    the smoothed images, so anything that appeared in only a few of them is ignored.
    Returns a float32 image (decimal numbers, so it can be updated smoothly later).
    """
    stack = np.stack([smooth(image) for image in images])   # images x height x width x 3
    return np.median(stack, axis=0).astype(np.float32)


def colour_difference(image, background):
    """How different each pixel's colour is from the background.

    For every pixel: the straight-line distance between its (B, G, R) values and
    the background's, i.e. sqrt(dB² + dG² + dR²). Returns one number per pixel.
    """
    difference = smooth(image).astype(np.float32) - background
    return np.sqrt(np.sum(difference ** 2, axis=2))


def measure_threshold(images, background):
    """Choose the detection threshold from the camera's own noise.

    In empty images, the colour difference to the background is just noise.
    We find the value that 99.9% of those pixels stay below, and add a 25% margin.
    Grainy footage (dim room, high gain) gives a higher threshold, clean footage
    a lower one, so the threshold adjusts itself to the room and camera settings.
    """
    noise = np.concatenate([colour_difference(image, background).ravel() for image in images])
    return 1.25 * np.percentile(noise, 99.9)


def update_background(background, image, rate):
    """Blend a little of the new image into the background, so that slow changes
    (shadows, daylight, lights warming up) become part of the "empty scene":

        background = (1 - rate) * background + rate * image

    The background is changed in place; nothing is returned.
    """
    cv2.accumulateWeighted(smooth(image).astype(np.float32), background, rate)


def frames_per_second(folder):
    """Work out the frame rate from the timestamps saved with the frames."""
    with open(os.path.join(folder, "timestamps.csv")) as csv_file:
        times = [float(row["timestamp"]) for row in csv.DictReader(csv_file)]
    return (len(times) - 1) / (times[-1] - times[0])


if __name__ == "__main__":
    name = sys.argv[1]
    folder = os.path.join("/mnt/usb/frisbee_frames", name)
    count = len([f for f in os.listdir(folder) if f.endswith(".png")])

    def load(number):
        return cv2.imread(os.path.join(folder, f"{number:04d}.png"))

    # E1: learn the empty scene and the noise level from the first 60 frames.
    first_images = [load(number) for number in range(60)]
    background = make_background(first_images)
    threshold = measure_threshold(first_images, background)
    fixed_background = background.copy()          # kept only for the comparison below

    # E2: the update rate: blend in 1/N of each frame, N = frames in UPDATE_SECONDS.
    fps = frames_per_second(folder)
    rate = 1 / (UPDATE_SECONDS * fps)
    print(f"Background from 60 frames. Threshold: {threshold:.1f}. "
          f"{fps:.0f} fps, so update rate {rate:.3f} per frame.")

    # Go through the rest of the clip, updating the background after every frame.
    for number in range(60, count):
        update_background(background, load(number), rate)

    # How many pixels of the last frame (no frisbee) look "different"?
    last = load(count - 1)
    print(f"Last frame, pixels above the threshold: "
          f"fixed background {np.sum(colour_difference(last, fixed_background) > threshold)}, "
          f"updated background {np.sum(colour_difference(last, background) > threshold)}")
