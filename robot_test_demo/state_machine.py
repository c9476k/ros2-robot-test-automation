"""Pure-Python mission state logic, unit-testable without ROS."""

VALID_STATES = {"IDLE", "RUNNING", "SUCCEEDED", "FAILED", "SAFE_STOP"}

_TRANSITIONS = {
    "IDLE": {"RUNNING", "SAFE_STOP"},
    "RUNNING": {"SUCCEEDED", "FAILED", "SAFE_STOP"},
    "SUCCEEDED": {"IDLE"},
    "FAILED": {"IDLE", "SAFE_STOP"},
    "SAFE_STOP": {"IDLE"},
}

def can_transition(current: str, target: str) -> bool:
    if current not in VALID_STATES or target not in VALID_STATES:
        return False
    return target in _TRANSITIONS[current]

def validate_rate(rate_hz: float) -> float:
    """Return a safe publish rate; reject non-positive / absurd values."""
    if rate_hz <= 0:
        raise ValueError("publish_rate_hz must be > 0")
    if rate_hz > 100:
        raise ValueError("publish_rate_hz must be <= 100")
    return float(rate_hz)
