#!/bin/bash
# Watch a recorded clip, repeating:
#
#     ./view.sh 720p30_side_01        # quarter speed (slow motion)
#     ./view.sh 720p30_side_01 1      # normal speed (any number works, e.g. 0.5)
#
# Looks for the clip in recordings/, then on the USB stick.
# Close the viewer window to stop.

cd "$(dirname "$0")"
source /opt/ros/jazzy/setup.bash
export FASTDDS_BUILTIN_TRANSPORTS=LARGE_DATA
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST

clip=recordings/$1
if [ ! -d "$clip" ]; then clip=/mnt/usb/frisbee_recordings/$1; fi
if [ -z "$1" ] || [ ! -d "$clip" ]; then
    echo "Usage: ./view.sh <clip name>. Clips available:"
    ls recordings /mnt/usb/frisbee_recordings 2>/dev/null
    exit 1
fi
# A replayed clip uses the same names as the live camera, so they cannot run together.
if pidof realsense2_camera_node > /dev/null; then
    echo "The camera is running. Stop it first (Ctrl+C in its terminal)."
    exit 1
fi

set -m                         # the replay must still obey the stop signal
ros2 bag play $clip --loop --rate ${2:-0.25} < /dev/null > /dev/null 2>&1 &
player=$!
trap 'kill -INT -- -$player 2>/dev/null' EXIT    # stop the replay when this script ends
ros2 run rqt_image_view rqt_image_view /camera/camera/color/image_raw 2> /dev/null
