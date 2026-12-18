"""launch_testing integration tests: node startup + topic output.

Run: colcon test --packages-select robot_test_demo
or:  launch_test test/test_status_publisher_launch.py
"""
import json
import time
import unittest

import launch
import launch_ros.actions
import launch_testing.actions
import launch_testing.markers
import pytest
import rclpy
from std_msgs.msg import String


@pytest.mark.launch_test
@launch_testing.markers.keep_alive
def generate_test_description():
    node = launch_ros.actions.Node(
        package="robot_test_demo",
        executable="status_publisher",
        parameters=[{"publish_rate_hz": 5.0, "mission_state": "IDLE"}],
    )
    return launch.LaunchDescription([node, launch_testing.actions.ReadyToTest()])


class TestStatusPublisher(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rclpy.init()

    @classmethod
    def tearDownClass(cls):
        rclpy.shutdown()

    def test_publishes_status_with_increasing_seq(self):
        node = rclpy.create_node("test_listener")
        received = []
        node.create_subscription(
            String, "/mission/status",
            lambda m: received.append(json.loads(m.data)), 10)
        deadline = time.time() + 10.0
        while len(received) < 3 and time.time() < deadline:
            rclpy.spin_once(node, timeout_sec=0.5)
        node.destroy_node()
        self.assertGreaterEqual(len(received), 3, "no /mission/status messages")
        self.assertEqual(received[0]["state"], "IDLE")
        seqs = [r["seq"] for r in received]
        self.assertEqual(seqs, sorted(seqs))
