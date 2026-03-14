#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32
import os
import random

class UltrasonicNode(Node):
    def __init__(self):
        super().__init__('ultrasonic_node')
        self.publisher_ = self.create_publisher(Float32, 'ultrasonic_distance', 10)
        self.timer = self.create_timer(0.5, self.timer_callback)
        
        self.get_logger().info('Ultrasonic node initialized')

    def timer_callback(self):
        # In real deployment, read from actual ultrasonic sensor
        # For Docker testing, simulate sensor readings
        if os.getenv('MOCK_HARDWARE', 'true') == 'true':
            # Simulate ultrasonic sensor readings in Docker
            distance = round(random.uniform(0.5, 3.0), 2)
            msg = Float32()
            msg.data = distance
            self.publisher_.publish(msg)
            self.get_logger().info(f'Simulated distance: {distance}m')
        else:
            # Real hardware reading would go here
            self.get_logger().info('Ultrasonic node running in real hardware mode')

def main(args=None):
    rclpy.init(args=args)
    node = UltrasonicNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()