"""Play a clip with the detected frisbee drawn on it.

Usage:
    python3 show_detections.py 720p30_side_01        # play in a window (quarter speed)
    python3 show_detections.py 720p30_side_01 save   # save the whole clip as a video on the USB stick
    python3 show_detections.py 720p30_side_01 demo   # save a short demo video in demos/ (for GitHub)

Green box: the frisbee as marked by hand (the right answer).
Red ellipse: what the detector found.
Yellow ellipse: what the detector found, but the frisbee is cut off by the image
edge, so the ellipse's shape is unreliable (a "partial" detection).
Keys in the window: space = pause / continue, q = quit.
"""
import os
import sys

import cv2

from detect import detect_clip, frames_per_second, load_frame
from evaluate import read_labels

SPEED = 0.25        # quarter speed, so the frisbee can be followed by eye
DEMO_MARGIN = 0.5   # demo videos: seconds kept before and after the hand-marked flight

GREEN, RED, YELLOW, WHITE = (0, 255, 0), (0, 0, 255), (0, 255, 255), (255, 255, 255)


def draw(image, detection, box, number):
    """Return a copy of the image with the hand-marked box (green), the detected
    ellipse (red, or yellow if partial), the frame number and a colour legend.
    """
    shown = image.copy()
    if box is not None:
        x, y, width, height = box
        cv2.rectangle(shown, (x, y), (x + width, y + height), GREEN, 1)
    if detection is not None:
        ellipse, partial = detection
        cv2.ellipse(shown, ellipse, YELLOW if partial else RED, 2)

    size = shown.shape[0] / 800                        # text size to suit the image height
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(shown, f"frame {number}", (20, 40), font, 1, WHITE, 2)
    legend = [("green box = marked by hand", GREEN),
              ("red ellipse = detection", RED),
              ("yellow ellipse = detection cut off by the image edge", YELLOW)]
    for line, (text, colour) in enumerate(legend):
        y = shown.shape[0] - 15 - int(35 * size) * (len(legend) - 1 - line)
        cv2.putText(shown, text, (20, y), font, size, colour, 2)
    return shown


if __name__ == "__main__":
    name = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "show"     # show, save or demo
    folder = os.path.join("/mnt/usb/frisbee_frames", name)

    found = detect_clip(name)                            # run the detector first
    labels = read_labels(name) if os.path.exists(f"labels/{name}.csv") else {}
    fps = frames_per_second(folder)
    delay = 1 / (fps * SPEED)                            # seconds between shown frames

    numbers = list(found)                                # the frames to show
    if mode == "demo" and labels:                        # only the flight, plus a margin
        margin = round(DEMO_MARGIN * fps)
        numbers = [n for n in numbers if min(labels) - margin <= n <= max(labels) + margin]

    if mode in ("save", "demo"):
        folder_out = "/mnt/usb/frisbee_demo" if mode == "save" else "demos"
        os.makedirs(folder_out, exist_ok=True)
        path = os.path.join(folder_out, f"{name}.mp4")
        height, width = load_frame(folder, 0).shape[:2]
        # H.264 ("avc1"): plays in web browsers and on GitHub
        video = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"avc1"), 1 / delay, (width, height))

    for number in numbers:
        shown = draw(load_frame(folder, number), found[number], labels.get(number), number)
        if mode in ("save", "demo"):
            video.write(shown)
            continue
        cv2.imshow("Detections (space = pause, q = quit)", shown)
        key = cv2.waitKey(int(1000 * delay)) & 0xFF
        if key == ord("q"):
            break
        if key == ord(" "):
            cv2.waitKey(0)                               # wait for any key to continue

    if mode in ("save", "demo"):
        video.release()
        print(f"Saved {path}")
    cv2.destroyAllWindows()
