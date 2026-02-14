#!/usr/bin/env python3
"""
EKF/NavSat Diagnostic Tool
Shows clean status of all localization topics without log spam.
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from nav_msgs.msg import Odometry
from sensor_msgs.msg import NavSatFix, Imu
import time
import os

class EKFDiagnostic(Node):
    def __init__(self):
        super().__init__('ekf_diagnostic')
        
        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        
        # Topic status tracking
        self.topics = {
            '/odometry/local': {'received': False, 'count': 0, 'last_time': None, 'type': 'odom'},
            '/odometry/gps': {'received': False, 'count': 0, 'last_time': None, 'type': 'odom'},
            '/odometry/global': {'received': False, 'count': 0, 'last_time': None, 'type': 'odom'},
            '/diff_drive_controller/odom': {'received': False, 'count': 0, 'last_time': None, 'type': 'odom'},
            '/gps/fix': {'received': False, 'count': 0, 'last_time': None, 'type': 'gps', 'status': -2},
            '/imu': {'received': False, 'count': 0, 'last_time': None, 'type': 'imu'},
        }
        
        # Subscribers
        self.create_subscription(Odometry, '/odometry/local', 
            lambda msg: self.odom_cb(msg, '/odometry/local'), qos)
        self.create_subscription(Odometry, '/odometry/gps', 
            lambda msg: self.odom_cb(msg, '/odometry/gps'), qos)
        self.create_subscription(Odometry, '/odometry/global', 
            lambda msg: self.odom_cb(msg, '/odometry/global'), qos)
        self.create_subscription(Odometry, '/diff_drive_controller/odom', 
            lambda msg: self.odom_cb(msg, '/diff_drive_controller/odom'), qos)
        self.create_subscription(NavSatFix, '/gps/fix', self.gps_cb, qos)
        self.create_subscription(Imu, '/imu', self.imu_cb, qos)
        
        # Print status every 2 seconds
        self.create_timer(2.0, self.print_status)
        self.start_time = time.time()
        
    def odom_cb(self, msg, topic):
        self.topics[topic]['received'] = True
        self.topics[topic]['count'] += 1
        self.topics[topic]['last_time'] = time.time()
        
    def gps_cb(self, msg):
        self.topics['/gps/fix']['received'] = True
        self.topics['/gps/fix']['count'] += 1
        self.topics['/gps/fix']['last_time'] = time.time()
        self.topics['/gps/fix']['status'] = msg.status.status
        self.topics['/gps/fix']['lat'] = msg.latitude
        self.topics['/gps/fix']['lon'] = msg.longitude
        
    def imu_cb(self, msg):
        self.topics['/imu']['received'] = True
        self.topics['/imu']['count'] += 1
        self.topics['/imu']['last_time'] = time.time()
        self.topics['/imu']['orientation'] = msg.orientation
        
    def print_status(self):
        os.system('clear')
        elapsed = time.time() - self.start_time
        
        print("=" * 60)
        print(f"  EKF/NavSat Diagnostic  |  Running: {elapsed:.0f}s")
        print("=" * 60)
        print()
        
        # Inputs section
        print("📥 INPUTS:")
        print("-" * 40)
        self._print_topic('/diff_drive_controller/odom', 'Wheel Odom')
        self._print_topic('/imu', 'IMU')
        self._print_gps_status()
        print()
        
        # Outputs section  
        print("📤 OUTPUTS (from EKF/NavSat):")
        print("-" * 40)
        self._print_topic('/odometry/local', 'Local (EKF Odom)')
        self._print_topic('/odometry/gps', 'GPS (NavSat)')
        self._print_topic('/odometry/global', 'Global (EKF Map)')
        print()
        
        # Diagnosis
        print("🔍 DIAGNOSIS:")
        print("-" * 40)
        self._diagnose()
        print()
        
    def _print_topic(self, topic, name):
        info = self.topics[topic]
        if info['received']:
            hz = info['count'] / max(1, time.time() - self.start_time)
            status = f"✅ {hz:.1f} Hz ({info['count']} msgs)"
        else:
            status = "❌ No data"
        print(f"  {name:25} {status}")
        
    def _print_gps_status(self):
        info = self.topics['/gps/fix']
        if info['received']:
            status_map = {-1: 'NO FIX ⚠️', 0: 'FIX', 1: 'SBAS FIX', 2: 'GBAS FIX'}
            gps_status = status_map.get(info['status'], f'Unknown({info["status"]})')
            hz = info['count'] / max(1, time.time() - self.start_time)
            lat = info.get('lat', 0)
            lon = info.get('lon', 0)
            print(f"  {'GPS Fix':25} ✅ {hz:.1f} Hz | Status: {gps_status}")
            print(f"  {'':25} Lat: {lat:.6f}, Lon: {lon:.6f}")
        else:
            print(f"  {'GPS Fix':25} ❌ No data")
            
    def _diagnose(self):
        wheel = self.topics['/diff_drive_controller/odom']['received']
        imu = self.topics['/imu']['received']
        gps = self.topics['/gps/fix']['received']
        gps_status = self.topics['/gps/fix'].get('status', -2)
        local = self.topics['/odometry/local']['received']
        gps_odom = self.topics['/odometry/gps']['received']
        global_odom = self.topics['/odometry/global']['received']
        
        if not wheel:
            print("  ⚠️  No wheel odometry - check diff_drive_controller")
        if not imu:
            print("  ⚠️  No IMU data - check IMU node")
        if not gps:
            print("  ⚠️  No GPS data - check GPS node")
        elif gps_status == -1:
            print("  ⚠️  GPS has no satellite fix - go outside!")
            
        if wheel and imu and not local:
            print("  ⚠️  Inputs OK but no /odometry/local - check ekf_filter_node_odom")
        if local and gps and gps_status >= 0 and not gps_odom:
            print("  ⚠️  Inputs OK but no /odometry/gps - check navsat_transform")
        if gps_odom and not global_odom:
            print("  ⚠️  GPS odom OK but no /odometry/global - check ekf_filter_node_map")
            
        if local and gps_odom and global_odom:
            print("  ✅ All systems working!")


def main():
    rclpy.init()
    node = EKFDiagnostic()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
