import speech_recognition as sr
from pymavlink import mavutil
import sys
import time
import cv2
from datetime import datetime
import os

def print_command_menu():
    header = f"{'VOICE COMMAND':<15} | {'ACTION':<25}"
    separator = "-" * 45
    print("\n" + separator)
    print(header)
    print(separator)
    commands = [
        ("Takeoff", "Arm & Climb to 3m"),
        ("Forward", "Move 3m Forward"),
        ("Left", "Move 3m Left"),
        ("Right", "Move 3m Right"),
        ("Stop", "Emergency Hover (Loiter)"),
        ("Land", "Land Drone"),
        ("Picture", "Capture Laptop Photo"),
    ]
    for cmd, act in commands:
        print(f"{cmd:<15} | {act:<25}")
    print(separator + "\n")

# --- MAVLINK CONNECTION ---
try:
    connection = mavutil.mavlink_connection('udpin:localhost:14551')
    connection.wait_heartbeat()
    print("SUCCESS: Connected to MAVProxy!")
    print_command_menu()
except Exception as e:
    print(f"FAILED: Connection Error: {e}")
    sys.exit()

def capture_photo():
    print(">>> TRIGGERING LAPTOP CAMERA...")
    cam = cv2.VideoCapture(0)
    time.sleep(1)
    ret, frame = cam.read()
    if ret:
        timestamp = datetime.now().strftime('%H%M%S')
        filename = f"drone_capture_{timestamp}.jpg"
        cv2.imwrite(filename, frame)
        print(f"--- PHOTO SAVED AS: {filename} ---")
        cv2.imshow("Drone View", frame)
        cv2.waitKey(2000)
        cv2.destroyAllWindows()
    else:
        print("!!! ERROR: Could not access laptop camera.")
    cam.release()

def set_guided_mode():
    connection.mav.set_mode_send(
        connection.target_system,
        mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
        4
    )

def send_velocity(vx, vy, vz, duration):
    set_guided_mode()
    type_mask = 0b0000111111000111

    connection.mav.set_position_target_local_ned_send(
        0, connection.target_system, connection.target_component,
        mavutil.mavlink.MAV_FRAME_BODY_NED,
        type_mask,
        0, 0, 0, vx, vy, vz, 0, 0, 0, 0, 0
    )

    time.sleep(duration)

    connection.mav.set_position_target_local_ned_send(
        0, connection.target_system, connection.target_component,
        mavutil.mavlink.MAV_FRAME_BODY_NED,
        type_mask,
        0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    )

def voice_control():
    r = sr.Recognizer()
    r.dynamic_energy_threshold = True
    r.pause_threshold = 0.5

    device_index_env = os.environ.get("MIC_DEVICE_INDEX")
    device_index = int(device_index_env) if device_index_env not in (None, "") else None

    mic = sr.Microphone(device_index=device_index) if device_index is not None else sr.Microphone()

    # Calibrate once to avoid the recognizer starting with an energy threshold that's too high.
    with mic as source:
        print("🎙️ Calibrating ambient noise (hold quiet for ~0.8s)...")
        r.adjust_for_ambient_noise(source, duration=0.8)
        print(f"✅ Energy threshold set to: {r.energy_threshold:.1f}")

    print("SYSTEM READY. REFRESHING EVERY 5 SECONDS...")

    with mic as source:
        while True:
            try:
                print("--- Listening (5s Window) ---")
                audio = r.listen(source, timeout=5, phrase_time_limit=3)
                text = r.recognize_google(audio).lower()
                print(f">> Heard: '{text}'")

                takeoff_words = ["takeoff", "take off", "up", "ascend", "fly", "start", "launch", "airborne", "rise", "climb", "get up"]
                if any(word in text for word in takeoff_words):
                    print("Executing: ARM & TAKEOFF")
                    set_guided_mode()
                    connection.mav.command_long_send(
                        connection.target_system, connection.target_component,
                        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
                        0, 1, 0, 0, 0, 0, 0, 0
                    )
                    connection.mav.command_long_send(
                        connection.target_system, connection.target_component,
                        mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
                        0, 0, 0, 0, 0, 0, 0, 3
                    )

                elif any(word in text for word in ["forward", "for ward", "front", "ahead", "straight", "advance", "forth", "onward", "move", "fo ward", "ward"]):
                    print("Executing: VELOCITY FORWARD")
                    send_velocity(2, 0, 0, 2)

                elif any(word in text for word in ["left", "lift", "let", "lept", "port", "west", "sideways left", "turn left", "move left", "sway left", "leftward"]):
                    print("Executing: VELOCITY LEFT")
                    send_velocity(0, -2, 0, 2)

                elif any(word in text for word in ["right", "write", "rite", "light", "starboard", "east", "sideways right", "turn right", "move right", "sway right", "rightward"]):
                    print("Executing: VELOCITY RIGHT")
                    send_velocity(0, 2, 0, 2)

                elif any(word in text for word in ["stop", "stay", "wait", "hold", "brake", "freeze", "halt", "hover", "loiter", "pause", "cease", "quit"]):
                    connection.mav.set_mode_send(connection.target_system, 1, 5)
                    print("Executing: EMERGENCY HOVER")

                elif any(word in text for word in ["land", "down", "come down", "descend", "ground", "landing", "touchdown", "set down", "drop", "return", "home"]):
                    connection.mav.set_mode_send(connection.target_system, 1, 9)
                    print("Executing: LANDING")

                elif any(word in text for word in ["picture", "photo", "capture", "click", "snap", "image", "shot", "take pic", "camera", "record", "view"]):
                    capture_photo()

            except sr.WaitTimeoutError:
                print("...Refreshing Ears...")
                continue

            except sr.UnknownValueError:
                print("...No clear speech detected...")
                continue

            except Exception as e:
                print(f"System Error: {e}")
                time.sleep(1)

if __name__ == "__main__":
    voice_control()
