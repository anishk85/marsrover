#!/usr/bin/env python3
"""
Launch file for Mallet detection on 3 cameras.
Usage:
  ros2 launch rover_description mallet_detection.launch.py \
    cam0_topic:=/rgbd_camera/image \
    cam1_topic:=/camera_1/image_raw \
    cam2_topic:=/camera_2/image_raw

If one node crashes, the others keep running.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch.event_handlers import OnProcessExit
from launch.actions import RegisterEventHandler


def generate_launch_description():

    # --- Declare camera topic arguments ---
    cam0_topic_arg = DeclareLaunchArgument(
        'cam0_topic',
        default_value='/rgbd_camera/image',
        description='Image topic for camera 0 (mallet_detection.py)'
    )
    cam1_topic_arg = DeclareLaunchArgument(
        'cam1_topic',
        default_value='/camera_1/image_raw',
        description='Image topic for camera 1 (mallet_detection1.py)'
    )
    cam2_topic_arg = DeclareLaunchArgument(
        'cam2_topic',
        default_value='/camera_2/image_raw',
        description='Image topic for camera 2 (mallet_detection2.py)'
    )

    # --- Node definitions ---
    # mallet_detection.py subscribes to /rgbd_camera/image internally
    mallet_cam0 = Node(
        package='rover_description',
        executable='mallet_detection.py',
        name='mallet_detector_cam0',
        output='screen',
        remappings=[
            ('/rgbd_camera/image', LaunchConfiguration('cam0_topic')),
        ],
        respawn=False,
    )

    # mallet_detection1.py subscribes to /camera_1/image_raw internally
    mallet_cam1 = Node(
        package='rover_description',
        executable='mallet_detection1.py',
        name='mallet_detector_cam1',
        output='screen',
        remappings=[
            ('/camera_1/image_raw', LaunchConfiguration('cam1_topic')),
        ],
        respawn=False,
    )

    # mallet_detection2.py subscribes to /camera_2/image_raw internally
    mallet_cam2 = Node(
        package='rover_description',
        executable='mallet_detection2.py',
        name='mallet_detector_cam2',
        output='screen',
        remappings=[
            ('/camera_2/image_raw', LaunchConfiguration('cam2_topic')),
        ],
        respawn=False,
    )

    # --- Crash-resilience: log on exit but don't kill others ---
    on_cam0_exit = RegisterEventHandler(
        OnProcessExit(
            target_action=mallet_cam0,
            on_exit=[LogInfo(msg='[WARN] mallet_detector_cam0 has exited!')],
        )
    )
    on_cam1_exit = RegisterEventHandler(
        OnProcessExit(
            target_action=mallet_cam1,
            on_exit=[LogInfo(msg='[WARN] mallet_detector_cam1 has exited!')],
        )
    )
    on_cam2_exit = RegisterEventHandler(
        OnProcessExit(
            target_action=mallet_cam2,
            on_exit=[LogInfo(msg='[WARN] mallet_detector_cam2 has exited!')],
        )
    )

    return LaunchDescription([
        cam0_topic_arg,
        cam1_topic_arg,
        cam2_topic_arg,
        mallet_cam0,
        mallet_cam1,
        mallet_cam2,
        on_cam0_exit,
        on_cam1_exit,
        on_cam2_exit,
    ])
