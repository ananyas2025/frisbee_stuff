#!/bin/bash
# Record the pilot clips with one command:
#
#     ./record.sh            # 6 clips at 30 fps, then 6 clips at 60 fps
#     ./record.sh 720p30     # only the 30 fps set
#     ./record.sh 480p60     # only the 60 fps set
#
# The script starts and stops the camera by itself. Before each clip it waits
# for you to press Enter, counts down "2... 1... THROW NOW", and stops the clip
# by itself. Clips are saved in recordings/<clip name>/. If the USB stick is
# open at /mnt/usb, each finished set is moved to /mnt/usb/frisbee_recordings/.
#
# Press Ctrl+C at any time to stop. Clips that already exist (here or on the
# USB stick) are skipped, so running it again carries on where you left off.


# ----- Settings -----
CLIPS="empty_01 side_01 side_02 side_03 tilt_01 approach_01"
EXPOSURE=100              # exposure in 0.1 ms: 10 ms = one flicker cycle of the lab lights
GAIN=96                   # electronic brightness boost, 0 to 128
SECONDS_AFTER_THROW=3.5   # keep recording this long after "THROW NOW"
SAFETY_LIMIT=20           # every clip is force-stopped after this many seconds
USB=/mnt/usb/frisbee_recordings
TOPICS="/camera/camera/color/image_raw
        /camera/camera/color/camera_info
        /camera/camera/color/metadata
        /camera/camera/aligned_depth_to_color/image_raw
        /camera/camera/aligned_depth_to_color/camera_info"


# ----- Preparation -----
cd "$(dirname "$0")"
mkdir -p recordings
source /opt/ros/jazzy/setup.bash
# Pass full images between ROS programs with fewer losses, and only look for
# ROS programs on this computer (so viewers can still find the camera).
export FASTDDS_BUILTIN_TRANSPORTS=LARGE_DATA
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
# Background programs (started with &) must still obey the stop signal.
set -m

camera=""      # process number of the running camera, if any
recorder=""    # process number of the running recorder, if any
recording=""   # name of the clip being recorded, if any

# Runs when the script ends for any reason (finished, q, Ctrl+C or an error):
# stop the recorder and the camera, and delete a clip that was cut off before
# it finished. The first line ignores further Ctrl+C, so cleanup always finishes.
cleanup() {
    trap '' INT HUP TERM
    if [ -n "$recorder" ]; then kill -INT $recorder 2>/dev/null; wait $recorder; fi
    if [ -n "$recording" ]; then rm -rf recordings/$recording; fi
    if [ -n "$camera" ]; then kill -INT -- -$camera 2>/dev/null; wait $camera; fi
}
trap cleanup EXIT


# ----- Steps -----
start_camera() {
    if [ "$1" = "720p30" ]; then profile=1280x720x30; else profile=848x480x60; fi
    echo "Starting the camera ($1)..."
    ros2 run realsense2_camera realsense2_camera_node --ros-args \
        -p rgb_camera.color_profile:=$profile \
        -p depth_module.depth_profile:=$profile \
        -p align_depth.enable:=true \
        -p rgb_camera.enable_auto_exposure:=false \
        -p rgb_camera.enable_auto_white_balance:=false \
        -p rgb_camera.exposure:=$EXPOSURE \
        -p rgb_camera.gain:=$GAIN \
        -p enable_gyro:=false \
        -p enable_accel:=false \
        < /dev/null > /tmp/camera.log 2>&1 &
    camera=$!
    for i in $(seq 20); do                     # wait up to 20 s for the camera
        if grep -q "RealSense Node Is Up" /tmp/camera.log; then return; fi
        sleep 1
    done
    echo "The camera did not start. Unplug it, plug it back in, and try again."
    exit 1
}

stop_camera() {
    # "ros2 run" starts the camera program as a child. The minus sign sends
    # Ctrl+C to both of them (their process group), as a terminal would.
    kill -INT -- -$camera
    wait $camera
    camera=""
}

record_clip() {
    name=$1
    while true; do
        if [ $(df --output=avail -k . | tail -1) -lt 2000000 ]; then
            echo "Less than 2 GB of disk space left. Stopping."
            exit 1
        fi
        echo
        read -p "Next clip: $name. Press Enter to start (q = quit): " answer
        if [ "$answer" = "q" ]; then exit 0; fi

        # Start the recorder. timeout stops it after SAFETY_LIMIT seconds no matter
        # what; < /dev/null stops it from reading the keyboard (which would freeze it).
        recording=$name
        timeout -s INT -k 5 $SAFETY_LIMIT ros2 bag record -o recordings/$name \
            --max-cache-size 500000000 --topics $TOPICS \
            < /dev/null > /tmp/recorder.log 2>&1 &
        recorder=$!

        # Nothing is saved until the recorder has found the camera topics.
        for i in $(seq 20); do                  # wait up to 10 s
            if grep -q "All requested topics are subscribed" /tmp/recorder.log; then break; fi
            sleep 0.5
        done
        if ! grep -q "All requested topics are subscribed" /tmp/recorder.log; then
            echo "The recorder could not find the camera. Details: /tmp/recorder.log"
            exit 1
        fi

        echo "2..."; sleep 1
        echo "1..."; sleep 1
        if [ "$name" = "${name%empty_01}" ]; then
            echo ">>> THROW NOW <<<"
        else
            echo ">>> (empty clip: keep everyone out of view) <<<"
        fi
        sleep $SECONDS_AFTER_THROW

        kill -INT $recorder      # same as pressing Ctrl+C: stop and save
        recording=""             # the clip is complete: never delete it now
        wait $recorder
        recorder=""
        echo "Saved: recordings/$name"

        read -p "Keep it? Enter = yes, r = record again: " answer
        if [ "$answer" = "r" ]; then rm -r recordings/$name; else return; fi
    done
}

move_to_usb() {
    if ! mountpoint -q /mnt/usb; then
        echo "USB stick not open at /mnt/usb: the clips stay in recordings/."
        return
    fi
    echo "Copying the $1 clips to the USB stick (about 3 minutes)..."
    mkdir -p $USB
    for clip in recordings/$1_*; do
        name=$(basename $clip)
        cp -r $clip $USB/ && sync
        # Delete the laptop copy only if the USB copy is identical.
        if diff -r $clip $USB/$name > /dev/null; then
            rm -r $clip
            echo "  $name: on the USB stick"
        else
            echo "  $name: copy FAILED, kept in recordings/"
        fi
    done
}


# ----- Main -----
if [ -z "$1" ]; then modes="720p30 480p60"; else modes=$1; fi
for mode in $modes; do
    if [ "$mode" != "720p30" ] && [ "$mode" != "480p60" ]; then
        echo "Usage: ./record.sh   or   ./record.sh 720p30   or   ./record.sh 480p60"
        exit 1
    fi
done
if pidof realsense2_camera_node > /dev/null; then
    echo "The camera is already running in another terminal. Stop it there (Ctrl+C) first."
    exit 1
fi

for mode in $modes; do
    # Which clips of this set still need recording?
    todo=""
    for clip in $CLIPS; do
        if [ ! -d recordings/${mode}_$clip ] && [ ! -d $USB/${mode}_$clip ]; then
            todo="$todo ${mode}_$clip"
        fi
    done
    if [ -z "$todo" ]; then
        echo "All $mode clips already recorded."
        continue
    fi

    echo
    echo "===== $mode set: do not move the camera or change the lights ====="
    start_camera $mode
    for name in $todo; do
        record_clip $name
    done
    stop_camera
    move_to_usb $mode
done

echo
echo "All done."
