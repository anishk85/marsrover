#!/usr/bin/env python3
"""
Relay RealSense point cloud data with sim-time stamps.

This node subscribes to real camera point cloud data (wall-clock timestamps)
and republishes it with the current clock time (sim-time when use_sim_time=True).
This allows STVL and Nav2 to use real camera data while TF transforms come
from Gazebo simulation.
"""
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import PointCloud2


class PointCloudRelay(Node):
    def __init__(self):
        super().__init__('pointcloud_relay')

        self.declare_parameter('input_topic', '/camera/camera/depth/color/points')
        self.declare_parameter('output_topic', '/rgbd_camera/points')

        input_topic = self.get_parameter('input_topic').value
        output_topic = self.get_parameter('output_topic').value

        # Match RealSense QoS: RELIABLE publisher
        sensor_qos = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            history=HistoryPolicy.KEEP_LAST,
            depth=5
        )

        self.pub = self.create_publisher(PointCloud2, output_topic, 10)
        self.sub = self.create_subscription(
            PointCloud2, input_topic, self.callback, sensor_qos
        )
        self.get_logger().info(
            f'Relaying {input_topic} -> {output_topic} (re-stamping to current clock)'
        )

    def callback(self, msg):
        # Re-stamp with current clock time (sim_time when use_sim_time=True)
        msg.header.stamp = self.get_clock().now().to_msg()
        self.pub.publish(msg)


def main():
    rclpy.init()
    node = PointCloudRelay()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
