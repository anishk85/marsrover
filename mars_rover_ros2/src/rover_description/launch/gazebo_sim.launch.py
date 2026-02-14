#!/usr/bin/env python3
import os
import re
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

def resolve_package_path(urdf_content, pkg_path):
    """Replace package:// URIs and hardcoded paths with absolute paths"""
    mesh_path = os.path.join(pkg_path, 'meshes')
    config_path = os.path.join(pkg_path, 'config', 'controllers.yaml')
    
    # Replace package://rover_description/meshes
    urdf_content = urdf_content.replace(
        'package://rover_description/meshes',
        f'file://{mesh_path}'
    )
    
    # Regex to replace the hardcoded controllers.yaml path
    # Matches <parameters>.../config/controllers.yaml</parameters>
    pattern = r'<parameters>.*controllers\.yaml</parameters>'
    # check for alternatives to fix the fixed controllers yaml path in urdf 
    replacement = f'<parameters>{config_path}</parameters>'
    urdf_content = re.sub(pattern, replacement, urdf_content)
    
    return urdf_content

def generate_launch_description():
    pkg_path = get_package_share_directory('rover_description')
    ros_gz_sim_dir = get_package_share_directory('ros_gz_sim')
    urdf_path = os.path.join(pkg_path, 'urdf', 'rover.urdf')
    world_file = os.path.join(pkg_path, 'worlds', 'agriculture.world')
    
    # Build GZ_SIM_RESOURCE_PATH so Gazebo can resolve package:// URIs
    # for both URDF meshes and world file models/textures
    share_dir = os.path.dirname(pkg_path)  # .../install/rover_description/share
    pkg_models_dir = os.path.join(pkg_path, 'models')
    existing_gz_path = os.environ.get('GZ_SIM_RESOURCE_PATH', '')
    gz_resource_path = f'{share_dir}:{pkg_path}:{pkg_models_dir}'
    if existing_gz_path:
        gz_resource_path = f'{gz_resource_path}:{existing_gz_path}'
    
    set_gz_resource_path = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=gz_resource_path
    )
    
    with open(urdf_path, 'r') as infp:
        robot_description = infp.read()
    
    # Process the URDF to fix paths
    robot_description = resolve_package_path(robot_description, pkg_path)

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_dir, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': f'-r {world_file}',
        }.items()
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description, 'use_sim_time': True}]
    )
    
    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'],
        output='screen'
    )

    # Lidar bridge only — camera data comes from real RealSense D415
    lidar_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
        ],
        output='screen'
    )

    # Relay RealSense point cloud → /rgbd_camera/points with sim-time stamps
    # so STVL can match TF timestamps from the Gazebo simulation
    pointcloud_relay = Node(
        package='rover_description',
        executable='pointcloud_relay.py',
        name='pointcloud_relay',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'input_topic': '/camera/camera/depth/color/points',
            'output_topic': '/rgbd_camera/points',
        }]
    )
    
    imu_gps_bridge = Node(
    package='ros_gz_bridge',
    executable='parameter_bridge',
    arguments=[
       '/imu@sensor_msgs/msg/Imu[gz.msgs.IMU',
       '/gps/fix@sensor_msgs/msg/NavSatFix[gz.msgs.NavSat',
    ],
    output='screen'
    )
    
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-topic', 'robot_description',
            '-name', 'mars_rover',
            '-x', '0.0',
            '-y', '0.0',
            '-z', '0.5',
            '-allow_renaming', 'true'
        ],
        output='screen'
    )   

    return LaunchDescription([
        set_gz_resource_path,
        gz_sim,
        clock_bridge,
        lidar_bridge,
        imu_gps_bridge,
        pointcloud_relay,
        robot_state_publisher,
        spawn_robot, 
    ])

