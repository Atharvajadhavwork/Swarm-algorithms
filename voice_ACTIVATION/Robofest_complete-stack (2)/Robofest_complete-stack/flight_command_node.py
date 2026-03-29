from pymavlink import mavutil
import time

TAKEOFF_ALT = 3  # Matches your reference
GUIDED_MODE = 4  # ArduCopter GUIDED

def set_guided_mode(connection):
    """Uses the method from your working reference for reliability"""
    print("  [DEBUG] Switching to GUIDED mode...")
    connection.mav.set_mode_send(
        connection.target_system,
        mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
        GUIDED_MODE
    )
    time.sleep(0.5)

def send_velocity(connection, vx, vy, vz, duration=2):
    """
    Moves the drone at a set velocity for a set duration.
    Uses MAV_FRAME_BODY_NED so:
    vx+ = Forward, vy+ = Right, vz+ = Down
    """
    set_guided_mode(connection)
    # Mask to ignore position/accel and only use velocity
    type_mask = 0b0000111111000111 

    print(f"  [DEBUG] Sending Velocity: vx={vx}, vy={vy}")
    connection.mav.set_position_target_local_ned_send(
        0, connection.target_system, connection.target_component,
        mavutil.mavlink.MAV_FRAME_BODY_NED,
        type_mask,
        0, 0, 0,    # Position (ignored)
        vx, vy, vz, # Velocity in m/s
        0, 0, 0,    # Acceleration (ignored)
        0, 0        # Yaw (ignored)
    )
    
    time.sleep(duration)

    # Stop the movement after duration
    connection.mav.set_position_target_local_ned_send(
        0, connection.target_system, connection.target_component,
        mavutil.mavlink.MAV_FRAME_BODY_NED,
        type_mask,
        0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    )

def flight_command_node(intent, connection, vehicle_state=None):
    if intent == "TAKEOFF":
        print("🚀 EXECUTING: ARM & TAKEOFF")
        set_guided_mode(connection)
        
        # ARM Command
        connection.mav.command_long_send(
            connection.target_system, connection.target_component,
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            0, 1, 0, 0, 0, 0, 0, 0
        )
        time.sleep(2) # Wait for motors to spin up
        
        # TAKEOFF Command
        connection.mav.command_long_send(
            connection.target_system, connection.target_component,
            mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
            0, 0, 0, 0, 0, 0, 0, TAKEOFF_ALT
        )

    elif intent == "FORWARD":
        send_velocity(connection, 2, 0, 0)

    elif intent == "LEFT":
        send_velocity(connection, 0, -2, 0)

    elif intent == "RIGHT":
        send_velocity(connection, 0, 2, 0)

    elif intent == "STOP":
        print("🛑 EXECUTING: LOITER (STOP)")
        # Mode 5 = LOITER in ArduCopter
        connection.mav.set_mode_send(connection.target_system, 1, 5)

    elif intent == "LAND":
        print("⬇️ EXECUTING: LAND")
        # Mode 9 = LAND in ArduCopter
        connection.mav.set_mode_send(connection.target_system, 1, 9)