import json
import sys
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String
from robot_test_demo.state_machine import validate_rate, VALID_STATES

class StatusPublisher(Node):
    def __init__(self):
        super().__init__("status_publisher")
        self.declare_parameter("publish_rate_hz", 2.0)
        self.declare_parameter("mission_state", "IDLE")
        rate = validate_rate(float(self.get_parameter("publish_rate_hz").value))
        state = str(self.get_parameter("mission_state").value)
        if state not in VALID_STATES:
            raise ValueError(f"invalid mission_state: {state}")
        self._state = state
        self._seq = 0
        self._pub = self.create_publisher(String, "/mission/status", 10)
        self._timer = self.create_timer(1.0 / rate, self._tick)
        self.get_logger().info(f"status_publisher up: state={state} rate={rate}Hz")

    def _tick(self):
        self._seq += 1
        msg = String()
        msg.data = json.dumps({"state": self._state, "seq": self._seq})
        self._pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    try:
        node = StatusPublisher()
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        rclpy.shutdown()
        raise SystemExit(1)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == "__main__":
    main()
