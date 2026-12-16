"""Turn a recorded clip (ROS bag) into numbered images.

Usage:
    python3 bag_to_frames.py 720p30_side_01

The images go next to the clip: frames/<clip>/ for a clip in recordings/,
or /mnt/usb/frisbee_frames/<clip>/ for a clip on the USB stick.
"""
import os
import sys

import cv2
import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import Image

COLOR_TOPIC = "/camera/camera/color/image_raw"


def read_color_frames(clip):
    """Read every colour image in a clip.

    Returns a list of (timestamp, image) pairs, in recording order.
    timestamp: when the camera took the picture, in seconds.
    image: a NumPy array of height x width x 3, in OpenCV's BGR colour order.
    """
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=clip), rosbag2_py.ConverterOptions())
    reader.set_filter(rosbag2_py.StorageFilter(topics=[COLOR_TOPIC]))  # colour images only

    frames = []
    while reader.has_next():
        topic, data, receive_time = reader.read_next()
        msg = deserialize_message(data, Image)       # raw bytes -> Image message

        timestamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        pixels = np.frombuffer(msg.data, dtype=np.uint8)
        image = pixels.reshape(msg.height, msg.width, 3)    # rows x columns x (R, G, B)
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)      # OpenCV expects B, G, R
        frames.append((timestamp, image))
    return frames


def save_frames(frames, folder):
    """Save each image as a numbered PNG (0000.png, 0001.png, ...) in folder,
    plus timestamps.csv, which says when each image was taken.
    """
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "timestamps.csv"), "w") as csv_file:
        csv_file.write("frame,timestamp\n")
        for number, (timestamp, image) in enumerate(frames):
            cv2.imwrite(os.path.join(folder, f"{number:04d}.png"), image)
            csv_file.write(f"{number},{timestamp:.6f}\n")


if __name__ == "__main__":
    name = sys.argv[1]
    clip = os.path.join("recordings", name)
    folder = os.path.join("frames", name)
    if not os.path.isdir(clip):
        clip = os.path.join("/mnt/usb/frisbee_recordings", name)
        folder = os.path.join("/mnt/usb/frisbee_frames", name)

    frames = read_color_frames(clip)

    first_time = frames[0][0]
    last_time = frames[-1][0]
    duration = last_time - first_time
    height, width, _ = frames[0][1].shape
    print(f"{len(frames)} frames of {width}x{height}")
    print(f"{duration:.2f} s long, so about {(len(frames) - 1) / duration:.1f} frames per second")

    save_frames(frames, folder)
    print(f"Saved in {folder}/")
