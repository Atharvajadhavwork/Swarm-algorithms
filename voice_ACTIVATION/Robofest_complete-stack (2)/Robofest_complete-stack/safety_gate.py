# -----------------------------
# SAFETY GATE CONFIGURATION
# -----------------------------
CONFIDENCE_THRESHOLDS = {
    "STOP": 0.20,
    "FORWARD": 0.55,
    "LEFT": 0.55,
    "RIGHT": 0.55,
    "TAKEOFF": 0.75,
    "LAND": 0.75
}

def safety_gate(intent, confidence, vehicle_state):
    """
    Input:
        intent (string or None)
        confidence (0.0 - 1.0)
        vehicle_state (dict)

    Output:
        True  -> allow command
        False -> block command
    """

    if intent is None:
        return False

    # STOP is always allowed
    if intent == "STOP":
        return True

    required_conf = CONFIDENCE_THRESHOLDS.get(intent, 1.0)
    if confidence < required_conf:
        print(f"BLOCKED: Low confidence for {intent}")
        return False

    # --- VEHICLE STATE CHECKS ---
    if intent == "TAKEOFF":
        if vehicle_state.get("armed") is True:
            print("BLOCKED: Already armed")
            return False

    if intent in ["FORWARD", "LEFT", "RIGHT"]:
        if vehicle_state.get("armed") is False:
            print("BLOCKED: Drone not armed")
            return False

    if intent == "LAND":
        if vehicle_state.get("armed") is False:
            print("BLOCKED: Already landed")
            return False

    return True
