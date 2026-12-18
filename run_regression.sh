#!/usr/bin/env bash
# One-click regression: unit tests first (fast), then launch tests.
set -e
cd "$(dirname "$0")"
echo "== unit tests (no ROS needed) =="
python3 -m pytest test/test_state_machine.py -v
echo "== launch tests (needs ROS 2 Humble sourced + colcon build) =="
if command -v launch_test >/dev/null 2>&1; then
  launch_test test/test_status_publisher_launch.py
else
  echo "launch_test not found: source /opt/ros/humble/setup.bash first, skipping"
fi
echo "== regression done =="
