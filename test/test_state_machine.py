import pytest
from robot_test_demo.state_machine import can_transition, validate_rate

def test_normal_transition():
    assert can_transition("IDLE", "RUNNING")
    assert can_transition("RUNNING", "SUCCEEDED")

def test_illegal_transition_rejected():
    assert not can_transition("IDLE", "SUCCEEDED")
    assert not can_transition("SUCCEEDED", "RUNNING")

def test_unknown_state_rejected():
    assert not can_transition("BOGUS", "IDLE")
    assert not can_transition("IDLE", "BOGUS")

def test_safe_stop_always_reachable_from_running():
    assert can_transition("RUNNING", "SAFE_STOP")
    assert can_transition("SAFE_STOP", "IDLE")

def test_rate_validation():
    assert validate_rate(2.0) == 2.0
    with pytest.raises(ValueError):
        validate_rate(0)
    with pytest.raises(ValueError):
        validate_rate(-1)
    with pytest.raises(ValueError):
        validate_rate(1000)
