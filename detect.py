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

LEARN_SECONDS = 1.0     # the empty scene is learned from the first second of each clip
UPDATE_SECONDS = 0.25   # how fast the background follows slow changes (see update_background)
MIN_AREA = 0.0001       # smallest blob that can be the frisbee, as a fraction of the image
EDGE_MARGIN = 0.015     # a blob this close to the image edge (fraction of the width) is "partial";
                        # chosen by eye on 6 examples (see docs/da_review_2026-12-17_edge_flag.md)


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


def find_frisbee(difference, threshold, min_area):
    """Find the frisbee: the biggest blob of pixels that differ from the background.

    Returns (ellipse, partial), or None if there is no blob of at least min_area pixels.
      ellipse: ((centre_x, centre_y), (width, height), angle), as fitted by OpenCV
      partial: True if the blob reaches (or nearly reaches) the image edge. The frisbee
               may then be partly out of view: its shape is wrong, and its centre is the
               centre of the visible part only, so it lies inward of the true centre.
    """
    mask = (difference > threshold).astype(np.uint8)       # 1 = different, 0 = same
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))   # remove specks
    blobs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if len(blobs) == 0:
        return None
    biggest = max(blobs, key=cv2.contourArea)
    if cv2.contourArea(biggest) < min_area or len(biggest) < 5:   # an ellipse needs 5 points
        return None
    x, y, width, height = cv2.boundingRect(biggest)        # rectangle around the blob
    image_height, image_width = mask.shape
    margin = EDGE_MARGIN * image_width                     # 19 px at 720p, 13 px at 480p
    partial = (x <= margin or y <= margin or x + width >= image_width - margin
               or y + height >= image_height - margin)
    return cv2.fitEllipse(biggest), partial


def frames_per_second(folder):
    """Work out the frame rate from the timestamps saved with the frames."""
    with open(os.path.join(folder, "timestamps.csv")) as csv_file:
        times = [float(row["timestamp"]) for row in csv.DictReader(csv_file)]
    return (len(times) - 1) / (times[-1] - times[0])


def detect_clip(name):
    """Run the detector on a whole clip.

    The frames of the first LEARN_SECONDS are used to learn the empty scene and
    the noise level. Returns a dictionary: frame number -> (ellipse, partial) or None for
    every later frame.
    """
    folder = os.path.join("/mnt/usb/frisbee_frames", name)
    count = len([f for f in os.listdir(folder) if f.endswith(".png")])
    fps = frames_per_second(folder)
    learn = round(LEARN_SECONDS * fps)                  # 30 frames at 30 fps, 60 at 60 fps

    first_images = [load_frame(folder, number) for number in range(learn)]
    background = make_background(first_images)
    threshold = measure_threshold(first_images, background)
    rate = 1 / (UPDATE_SECONDS * fps)
    height, width = background.shape[:2]
    min_area = MIN_AREA * width * height
    print(f"{name}: learned the empty scene from {learn} frames, threshold {threshold:.1f}")

    found = {}
    for number in range(learn, count):
        image = load_frame(folder, number)
        found[number] = find_frisbee(colour_difference(image, background), threshold, min_area)
        update_background(background, image, rate)
    return found


def load_frame(folder, number):
    """Read frame number from a clip's folder of PNG images."""
    return cv2.imread(os.path.join(folder, f"{number:04d}.png"))


if __name__ == "__main__":
    found = detect_clip(sys.argv[1])
    for number, detection in found.items():
        if detection is not None:
            (x, y), (axis_1, axis_2), angle = detection[0]
            print(f"frame {number}: centre ({x:.0f}, {y:.0f}), axes {axis_1:.0f} x {axis_2:.0f} px, "
                  f"angle {angle:.0f}{'  (partial: at the image edge)' if detection[1] else ''}")
