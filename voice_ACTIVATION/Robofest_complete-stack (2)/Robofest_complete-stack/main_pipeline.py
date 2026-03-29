import numpy as np
import time
import os
from RAW_SOUND import get_audio_frame, SAMPLE_RATE
from noise_node import noise_node
from asr_node import asr_node
from normalize_node import normalize_node
from fuzzy_node import fuzzy_node, COMMANDS
from intent_node import intent_node
from safety_gate import safety_gate
from flight_command_node import flight_command_node
from logger_node import init_logger, log_command
from pymavlink import mavutil

# --- START OF CONNECTION LOGIC ---

# This creates the 'connection' variable that the error is complaining about
connection = mavutil.mavlink_connection('udp:127.0.0.1:14551')

print("📡 Waiting for MAVLink heartbeat...")
connection.wait_heartbeat()
print("✅ Heartbeat received!")

# --- END OF CONNECTION LOGIC ---
# ================== Initialization ==================
init_logger()

audio_buffer = []

ASR_BACKEND = os.environ.get("ASR_BACKEND", "vosk").strip().lower()
BUFFER_SECONDS = 3.0 if ASR_BACKEND == "whisper" else 1.0
VOICE_THRESHOLD = 0.003       # Will be auto-calibrated at startup

print("🚀 Pipeline Ready. Calibrating mic noise floor...")

# ------------------ Ambient calibration ------------------
_calibration_frames = []
_calibration_deadline = time.time() + 1.0
while time.time() < _calibration_deadline:
    frame = get_audio_frame()
    if frame is None:
        time.sleep(0.01)
        continue
    _calibration_frames.append(frame)

if _calibration_frames:
    _ambient = np.concatenate(_calibration_frames)
    ambient_rms = float(np.sqrt(np.mean(_ambient ** 2)))
    ambient_abs = np.abs(_ambient)
    # Use a percentile of absolute amplitude to estimate the "typical" background level.
    noise_floor = float(np.percentile(ambient_abs, 90))

    # Threshold should be above noise floor, but never absurdly high.
    # Typical speech RMS is often ~0.01–0.10 depending on hardware; we cap to stay usable.
    VOICE_THRESHOLD = max(noise_floor * 2.5, 0.002)
    VOICE_THRESHOLD = min(VOICE_THRESHOLD, 0.03)

    print(
        f"✅ Calibration done. ambient_rms={ambient_rms:.6f}, noise_floor(p90)={noise_floor:.6f}, "
        f"VOICE_THRESHOLD={VOICE_THRESHOLD:.6f}"
    )
else:
    print("⚠️ Calibration skipped (no audio frames). Using default VOICE_THRESHOLD.")

print("🎤 Speak into the mic...")

# ================== Main Loop ==================
# ================== Main Loop ==================
while True:
    # --- 1. GET TELEMETRY FOR SAFETY GATE ---
    # We must fetch the heartbeat to know if the drone is "armed"
    msg = connection.recv_match(type='HEARTBEAT', blocking=False)
    
    # Keep the last known state so the gate doesn't crash if msg is None
    if 'vehicle_state' not in locals():
        vehicle_state = {"armed": False, "airborne": False}

    if msg:
        # Update "armed" status (Bit 128)
        is_armed = bool(msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
        vehicle_state["armed"] = is_armed
        # Simple airborne check (if heartbeats show we are in a flight mode)
        vehicle_state["airborne"] = msg.custom_mode != 0 

    raw_audio = get_audio_frame()
    if raw_audio is None:
        continue

    # (Loudness and Buffer logic remains same...)
    rms = np.sqrt(np.mean(raw_audio ** 2))
    if rms > VOICE_THRESHOLD:
        clean_audio = noise_node(raw_audio)
        audio_buffer.append(clean_audio)

    if len(audio_buffer) * (len(raw_audio) / SAMPLE_RATE) >= BUFFER_SECONDS:
        buffered_audio = np.concatenate(audio_buffer)
        audio_buffer = []

        text = asr_node(buffered_audio)
        if text:
            print(f"\n🎤 Heard: {text}")

            # NLP Pipeline
            normalized = normalize_node(text)
            scores = fuzzy_node(normalized)
            intent, confidence = intent_node(scores)

            # --- 2. THE SAFETY GATE & EXECUTION BRIDGE ---
            status = "BLOCKED"
            
            # Your safety_gate.py requires (intent, confidence, vehicle_state)
            if safety_gate(intent, confidence, vehicle_state):
                # If gate allows, send to flight_command_node.py
                flight_command_node(intent, connection, vehicle_state)
                status = "EXECUTED"
                print(f"✅ COMMAND {intent} SENT")
            else:
                print(f"⚠️ SAFETY GATE: {intent} Rejected")

            log_command(text, intent, confidence, status)
        else:
            print("\n☁️ No speech detected...")

    time.sleep(0.01)

   