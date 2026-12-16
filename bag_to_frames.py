"""Turn a recorded clip (ROS bag) into numbered images.

Usage:
    python3 bag_to_frames.py 720p30_side_01

The images go next to the clip: frames/<clip>/ for a clip in recordings/,
or /mnt/usb/frisbee_frames/<clip>/ for a clip on the USB stick.
"""
import json
import os
import sys

import cv2
import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from realsense2_camera_msgs.msg import Metadata
from sensor_msgs.msg import Image

COLOR_TOPIC = "/camera/camera/color/image_raw"
METADATA_TOPIC = "/camera/camera/color/metadata"   # camera's notes on every frame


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

    # Sometimes the first image is left over from the previous clip (seconds
    # older than the rest). Drop it: real neighbouring frames are 1/30 s apart.
    while len(frames) > 1 and frames[1][0] - frames[0][0] > 1.0:
        frames.pop(0)
    return frames


def check_frames(clip, frames):
    """Report frames lost during recording, and the exposure and gain the camera used.

    The camera numbers every frame it takes (frame_number) and sends it, with the
    exposure and gain, in a metadata message that has the same timestamp as the image.
    If the images we have jump from camera frame 41 to 43, frame 42 was lost.
    Returns the number of lost frames.
    """
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=clip), rosbag2_py.ConverterOptions())
    reader.set_filter(rosbag2_py.StorageFilter(topics=[METADATA_TOPIC]))

    notes = {}                                        # timestamp -> the camera's notes
    while reader.has_next():
        topic, data, receive_time = reader.read_next()
        msg = deserialize_message(data, Metadata)
        timestamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        notes[timestamp] = json.loads(msg.json_data)  # text -> Python dictionary

    # The notes of the images we actually have (skip any whose notes went missing).
    frame_notes = [notes[timestamp] for timestamp, image in frames if timestamp in notes]
    numbers = [note["frame_number"] for note in frame_notes]

    lost = 0
    for previous, current in zip(numbers, numbers[1:]):     # neighbouring pairs
        if current - previous > 1:
            print(f"  lost {current - previous - 1} frame(s) after camera frame {previous}")
            lost += current - previous - 1
    print(f"Lost frames: {lost} of {numbers[-1] - numbers[0] + 1}")

    exposures = sorted({note["actual_exposure"] for note in frame_notes})
    gains = sorted({note["gain_level"] for note in frame_notes})
    print(f"Exposure used: {exposures} (100 = 10 ms), gain used: {gains}")
    return lost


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

    check_frames(clip, frames)
    save_frames(frames, folder)
    print(f"Saved in {folder}/")
