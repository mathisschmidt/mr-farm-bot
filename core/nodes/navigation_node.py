#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Float32
import os

class NavigationNode(Node):
    def __init__(self):
        super().__init__('navigation_node')
        self.cmd_vel_publisher_ = self.create_publisher(Twist, 'cmd_vel', 10)
        self.distance_subscription_ = self.create_subscription(
            Float32,
            'ultrasonic_distance',
            self.distance_callback,
            10)
        self.timer = self.create_timer(0.1, self.timer_callback)
        
        self.get_logger().info('Navigation node initialized')

    def distance_callback(self, msg):
        self.get_logger().info(f'Received distance: {msg.data}m')

    def timer_callback(self):
        # In real deployment, this node would handle navigation logic
        # For Docker testing, we can simulate navigation behavior
        if os.getenv('MOCK_HARDWARE', 'true') == 'true':
            # Simulate navigation behavior in Docker
            self.get_logger().info('Navigation node running in mock mode')
        else:
            # Real navigation logic would go here
            self.get_logger().info('Navigation node running in real hardware mode')

def main(args=None):
    rclpy.init(args=args)
    node = NavigationNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()