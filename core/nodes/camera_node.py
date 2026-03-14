#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
import os
import random

class CameraNode(Node):
    def __init__(self):
        super().__init__('camera_node')
        self.publisher_ = self.create_publisher(Image, 'camera/image_raw', 10)
        self.timer = self.create_timer(1.0, self.timer_callback)
        
        self.get_logger().info('Camera node initialized')

    def timer_callback(self):
        # In real deployment, capture from actual camera
        # For Docker testing, simulate camera output
        if os.getenv('MOCK_HARDWARE', 'true') == 'true':
            # Simulate camera image data in Docker
            self.get_logger().info('Simulated camera image captured')
            # In a real implementation, you would publish actual image data
        else:
            # Real camera capture would go here
            self.get_logger().info('Camera node running in real hardware mode')

def main(args=None):
    rclpy.init(args=args)
    node = CameraNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()