#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import os

class MotorNode(Node):
    def __init__(self):
        super().__init__('motor_node')
        self.publisher_ = self.create_publisher(Twist, 'cmd_vel', 10)
        self.subscription_ = self.create_subscription(
            Twist,
            'cmd_vel',
            self.cmd_vel_callback,
            10)
        self.timer = self.create_timer(0.1, self.timer_callback)
        
        self.get_logger().info('Motor node initialized')

    def cmd_vel_callback(self, msg):
        self.get_logger().info(f'Received command: linear.x={msg.linear.x}, angular.z={msg.angular.z}')

    def timer_callback(self):
        # In real deployment, control actual motors
        # For Docker testing, we can simulate motor behavior
        if os.getenv('MOCK_HARDWARE', 'true') == 'true':
            # Simulate motor behavior in Docker
            self.get_logger().info('Motor node running in mock mode')
        else:
            # Real hardware control would go here
            self.get_logger().info('Motor node running in real hardware mode')

def main(args=None):
    rclpy.init(args=args)
    node = MotorNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()