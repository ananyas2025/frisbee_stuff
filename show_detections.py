"""Play a clip with the detected frisbee drawn on it.

Usage:
    python3 show_detections.py 720p30_side_01        # play in a window (quarter speed)
    python3 show_detections.py 720p30_side_01 save   # save a video on the USB stick instead

Red ellipse: what the detector found (yellow if the frisbee is cut off by the
image edge, so its shape is unreliable). Green box: the hand-marked frisbee.
Keys in the window: space = pause / continue, q = quit.
"""
import os
import sys

import cv2

from detect import detect_clip, frames_per_second, load_frame
from evaluate import read_labels

SPEED = 0.25   # quarter speed, so the frisbee can be followed by eye


def draw(image, detection, box, number):
    """Return a copy of the image with the hand-marked box (green), the detected
    ellipse (red, or yellow if partial) and the frame number drawn on it.
    """
    shown = image.copy()
    if box is not None:
        x, y, width, height = box
        cv2.rectangle(shown, (x, y), (x + width, y + height), (0, 255, 0), 1)
    if detection is not None:
        ellipse, partial = detection
        colour = (0, 255, 255) if partial else (0, 0, 255)  # yellow if partial, else red
        cv2.ellipse(shown, ellipse, colour, 2)
    cv2.putText(shown, f"frame {number}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    return shown


if __name__ == "__main__":
    name = sys.argv[1]
    save = len(sys.argv) > 2 and sys.argv[2] == "save"
    folder = os.path.join("/mnt/usb/frisbee_frames", name)

    found = detect_clip(name)                            # run the detector first
    labels = read_labels(name) if os.path.exists(f"labels/{name}.csv") else {}
    delay = 1 / (frames_per_second(folder) * SPEED)      # seconds between shown frames

    if save:
        os.makedirs("/mnt/usb/frisbee_demo", exist_ok=True)
        path = f"/mnt/usb/frisbee_demo/{name}.mp4"
        height, width = load_frame(folder, 0).shape[:2]
        video = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 1 / delay, (width, height))

    for number, detection in found.items():
        shown = draw(load_frame(folder, number), detection, labels.get(number), number)
        if save:
            video.write(shown)
            continue
        cv2.imshow("Detections (space = pause, q = quit)", shown)
        key = cv2.waitKey(int(1000 * delay)) & 0xFF
        if key == ord("q"):
            break
        if key == ord(" "):
            cv2.waitKey(0)                               # wait for any key to continue

    if save:
        video.release()
        print(f"Saved {path}")
    cv2.destroyAllWindows()
