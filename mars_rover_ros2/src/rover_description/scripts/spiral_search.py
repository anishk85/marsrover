#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped, Point
from nav_msgs.msg import Odometry
from visualization_msgs.msg import Marker
from std_msgs.msg import Bool
import math
import numpy as np

def quaternion_from_euler(ai, aj, ak):
    ai /= 2.0; aj /= 2.0; ak /= 2.0
    ci = math.cos(ai); si = math.sin(ai)
    cj = math.cos(aj); sj = math.sin(aj)
    ck = math.cos(ak); sk = math.sin(ak)
    cc = ci*ck; cs = ci*sk; sc = si*ck; ss = si*sk

    q = np.empty((4, ))
    q[0] = sc * cj - cs * sj
    q[1] = cc * sj + ss * cj
    q[2] = cs * cj - sc * sj
    q[3] = cc * cj + ss * sj
    return q

class SpiralWaypointGenerator(Node):
    def __init__(self):
        super().__init__('spiral_waypoint_generator')

        # Parameters
        self.threshold_distance = 2.0
        self.mission_started = False
        self.initial_pose = None
        self.spiral_radius = 30.0
        self.step_increment = 0.1
        self.waypoints = []
        
        self.current_position = None
        self.ar_active = False

        # QoS Profiles
        qos_profile = 10

        # Subscribers
        self.odom_subscriber = self.create_subscription(Odometry, '/odometry/local', self.odom_callback, qos_profile)
        self.ar_subscriber = self.create_subscription(Bool, '/AR', self.ar_callback, qos_profile)
        self.start_sub = self.create_subscription(Bool, '/start_search', self.start_cb, 10)
        
        # Publishers
        self.goal_publisher = self.create_publisher(PoseStamped, '/goal_pose', qos_profile)
        self.marker_publisher = self.create_publisher(Marker, '/waypoints_marker', qos_profile)

        # Timer
        self.timer = self.create_timer(0.5, self.control_loop)

        self.get_logger().info("Spiral Search Node Started")

    def start_cb(self, msg):
        if msg.data:
            self.mission_started = True
            self.get_logger().info("Search signal received. Starting operation!")

    def ar_callback(self, msg):
        if msg.data:
            self.ar_active = True
            self.waypoints = [] 
            self.get_logger().warn("SPIRAL ABORTED: Marker detected.")

    def generate_spiral_waypoints(self):
        """Generate rectangular spiral waypoints expanding outward from initial position.
        
        Pattern: right → forward → left → backward, with each pair of sides
        increasing in length by `side_increment` meters.
        
            ┌──────────────┐
            │  ┌────────┐  │
            │  │  ┌──┐   │  │
            │  │  │  S→  │  │
            │  │  └──────┘  │
            │  └────────────┘
            └────────────────
        """
        waypoints = []
        
        # Rectangle spiral parameters
        spacing = 1.0           # meters between waypoints along a side
        side_increment = 2.0    # how much each pair of sides grows
        max_side_length = self.spiral_radius  # max side before stopping
        
        cx = self.initial_pose.x
        cy = self.initial_pose.y
        
        # Directions: right(+x), forward(+y), left(-x), backward(-y)
        dx = [1.0, 0.0, -1.0, 0.0]
        dy = [0.0, 1.0, 0.0, -1.0]
        
        side_length = side_increment  # start with first short side
        direction = 0                 # start heading right
        steps_at_current_length = 0   # count: 2 sides per length increase
        
        x, y = cx, cy
        
        while side_length <= max_side_length:
            # Walk along the current side
            num_points = max(1, int(side_length / spacing))
            step_x = dx[direction] * side_length / num_points
            step_y = dy[direction] * side_length / num_points
            
            for _ in range(num_points):
                x += step_x
                y += step_y
                
                waypoint = PoseStamped()
                waypoint.header.frame_id = 'odom'
                waypoint.header.stamp = self.get_clock().now().to_msg()
                waypoint.pose.position = Point(x=x, y=y, z=0.0)
                
                # Orient toward direction of travel
                yaw = math.atan2(dy[direction], dx[direction])
                q = self.euler_to_quaternion(0, 0, yaw)
                waypoint.pose.orientation.x = q[0]
                waypoint.pose.orientation.y = q[1]
                waypoint.pose.orientation.z = q[2]
                waypoint.pose.orientation.w = q[3]
                
                waypoints.append(waypoint)
            
            # Turn to next direction
            direction = (direction + 1) % 4
            steps_at_current_length += 1
            
            # Every 2 sides, increase the side length
            if steps_at_current_length == 2:
                steps_at_current_length = 0
                side_length += side_increment
        
        return waypoints

    def euler_to_quaternion(self, roll, pitch, yaw):
        qx = math.sin(roll/2) * math.cos(pitch/2) * math.cos(yaw/2) - math.cos(roll/2) * math.sin(pitch/2) * math.sin(yaw/2)
        qy = math.cos(roll/2) * math.sin(pitch/2) * math.cos(yaw/2) + math.sin(roll/2) * math.cos(pitch/2) * math.sin(yaw/2)
        qz = math.cos(roll/2) * math.cos(pitch/2) * math.sin(yaw/2) - math.sin(roll/2) * math.sin(pitch/2) * math.cos(yaw/2)
        qw = math.cos(roll/2) * math.cos(pitch/2) * math.cos(yaw/2) + math.sin(roll/2) * math.sin(pitch/2) * math.sin(yaw/2)
        return [qx, qy, qz, qw]

    def publish_waypoints_markers(self):
        # LINE_STRIP showing the rectangular spiral path
        path_marker = Marker()
        path_marker.header.frame_id = 'odom'
        path_marker.header.stamp = self.get_clock().now().to_msg()
        path_marker.ns = 'spiral_waypoints'
        path_marker.id = 0
        path_marker.type = Marker.LINE_STRIP
        path_marker.action = Marker.ADD
        path_marker.pose.orientation.w = 1.0
        path_marker.scale.x = 0.15  # line width
        path_marker.color.a = 0.8
        path_marker.color.g = 1.0  # green path

        for wp in self.waypoints:
            path_marker.points.append(wp.pose.position)

        self.marker_publisher.publish(path_marker)

        # Sphere markers at each waypoint
        points_marker = Marker()
        points_marker.header.frame_id = 'odom'
        points_marker.header.stamp = self.get_clock().now().to_msg()
        points_marker.ns = 'spiral_waypoints'
        points_marker.id = 1
        points_marker.type = Marker.SPHERE_LIST
        points_marker.action = Marker.ADD
        points_marker.pose.orientation.w = 1.0
        points_marker.scale.x = 0.3
        points_marker.scale.y = 0.3
        points_marker.scale.z = 0.3
        points_marker.color.a = 1.0
        points_marker.color.r = 1.0  # red dots
        points_marker.color.g = 0.3

        for wp in self.waypoints:
            points_marker.points.append(wp.pose.position)

        self.marker_publisher.publish(points_marker)

    def odom_callback(self, msg):
        self.current_position = msg.pose.pose.position

    def control_loop(self):
        if not self.mission_started: return
        if self.ar_active or self.current_position is None: return

        if self.initial_pose is None:
            self.initial_pose = self.current_position
            self.waypoints = self.generate_spiral_waypoints()
            self.get_logger().info(f"Generated {len(self.waypoints)} waypoints.")
        
        self.publish_waypoints_markers()
        
        if self.waypoints:
            if self.ar_active: return
            next_wp = self.waypoints[0].pose.position
            distance = math.sqrt((self.current_position.x - next_wp.x)**2 +
                                 (self.current_position.y - next_wp.y)**2)
            
            if distance < self.threshold_distance:
                goal_msg = self.waypoints.pop(0)
                # SYNC FIX: Ensure the published goal has the absolute LATEST time
                # Or set to 0.0 (rclpy.time.Time().to_msg()) if Nav2 is being stubborn
                goal_msg.header.stamp = rclpy.time.Time().to_msg()
                self.goal_publisher.publish(goal_msg)
                self.get_logger().info("Next waypoint published.")
        else:
            self.get_logger().info("Spiral Search Finished", once=True)

def main(args=None):
    rclpy.init(args=args)
    node = SpiralWaypointGenerator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()

if __name__ == '__main__':
    main()