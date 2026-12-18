"""Make small looping GIF previews of the demo videos, for the README.

GitHub does not play MP4 files stored in a repository, but it shows GIFs.

Usage:
    python3 make_gifs.py      # demos/*.mp4 -> demos/previews/*.gif
"""
import glob
import os

import cv2
from PIL import Image

WIDTH = 400        # width of the GIFs in pixels: small, so they load quickly
GIF_FPS = 7.5      # frames per second shown: every frame at 30 fps, every 2nd at 60 fps
COLOURS = 64       # colours per frame (a GIF can have at most 256; fewer = smaller file)
OVERLAY = [255, 0, 0, 0, 255, 0, 255, 255, 0, 255, 255, 255]   # red, green, yellow, white


def to_gif_frame(image):
    """Reduce an RGB image to COLOURS colours for the GIF. The colours of the
    drawings (red, green, yellow, white) are always kept exactly, so they stay visible.
    """
    picture = Image.fromarray(image)
    scene = picture.quantize(COLOURS - 4, dither=Image.Dither.NONE).getpalette()[:(COLOURS - 4) * 3]
    palette = Image.new("P", (1, 1))
    palette.putpalette(scene + OVERLAY + [0] * (768 - 3 * COLOURS))
    return picture.quantize(palette=palette, dither=Image.Dither.NONE)


def make_gif(path, out):
    """Turn one MP4 video into a smaller, looping GIF."""
    video = cv2.VideoCapture(path)
    step = max(1, round(video.get(cv2.CAP_PROP_FPS) / GIF_FPS))   # keep every step-th frame
    frames = []
    number = 0
    while True:
        ok, image = video.read()
        if not ok:
            break
        if number % step == 0:
            height = round(image.shape[0] * WIDTH / image.shape[1])
            small = cv2.resize(image, (WIDTH, height), interpolation=cv2.INTER_AREA)
            frames.append(to_gif_frame(cv2.cvtColor(small, cv2.COLOR_BGR2RGB)))
        number += 1
    frames[0].save(out, save_all=True, append_images=frames[1:],
                   duration=round(1000 / GIF_FPS), loop=0, optimize=True)


if __name__ == "__main__":
    os.makedirs("demos/previews", exist_ok=True)
    for path in sorted(glob.glob("demos/*.mp4")):
        out = os.path.join("demos/previews", os.path.basename(path).replace(".mp4", ".gif"))
        make_gif(path, out)
        print(f"{out}: {os.path.getsize(out) / 1e6:.1f} MB")
