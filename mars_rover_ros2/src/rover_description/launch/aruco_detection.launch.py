#!/usr/bin/env python3
"""
Launch file for ArUco detection on 3 cameras.
Usage:
  ros2 launch rover_description aruco_detection.launch.py \
    cam0_topic:=/camera/camera/color/image_raw \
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
        default_value='/camera/camera/color/image_raw',
        description='Image topic for camera 0 (aruco_detection.py)'
    )
    cam1_topic_arg = DeclareLaunchArgument(
        'cam1_topic',
        default_value='/camera_1/image_raw',
        description='Image topic for camera 1 (aruco_detection1.py)'
    )
    cam2_topic_arg = DeclareLaunchArgument(
        'cam2_topic',
        default_value='/camera_2/image_raw',
        description='Image topic for camera 2 (aruco_detection2.py)'
    )

    # --- Node definitions ---
    # aruco_detection.py subscribes to /camera/camera/color/image_raw internally
    aruco_cam0 = Node(
        package='rover_description',
        executable='aruco_detection.py',
        name='aruco_detector_cam0',
        output='screen',
        remappings=[
            ('/camera/camera/color/image_raw', LaunchConfiguration('cam0_topic')),
        ],
        respawn=False,
    )

    # aruco_detection1.py subscribes to /camera_1/image_raw internally
    aruco_cam1 = Node(
        package='rover_description',
        executable='aruco_detection1.py',
        name='aruco_detector_cam1',
        output='screen',
        remappings=[
            ('/camera_1/image_raw', LaunchConfiguration('cam1_topic')),
        ],
        respawn=False,
    )

    # aruco_detection2.py subscribes to /camera_2/image_raw internally
    aruco_cam2 = Node(
        package='rover_description',
        executable='aruco_detection2.py',
        name='aruco_detector_cam2',
        output='screen',
        remappings=[
            ('/camera_2/image_raw', LaunchConfiguration('cam2_topic')),
        ],
        respawn=False,
    )

    # --- Crash-resilience: log on exit but don't kill others ---
    on_cam0_exit = RegisterEventHandler(
        OnProcessExit(
            target_action=aruco_cam0,
            on_exit=[LogInfo(msg='[WARN] aruco_detector_cam0 has exited!')],
        )
    )
    on_cam1_exit = RegisterEventHandler(
        OnProcessExit(
            target_action=aruco_cam1,
            on_exit=[LogInfo(msg='[WARN] aruco_detector_cam1 has exited!')],
        )
    )
    on_cam2_exit = RegisterEventHandler(
        OnProcessExit(
            target_action=aruco_cam2,
            on_exit=[LogInfo(msg='[WARN] aruco_detector_cam2 has exited!')],
        )
    )

    return LaunchDescription([
        cam0_topic_arg,
        cam1_topic_arg,
        cam2_topic_arg,
        aruco_cam0,
        aruco_cam1,
        aruco_cam2,
        on_cam0_exit,
        on_cam1_exit,
        on_cam2_exit,
    ])
