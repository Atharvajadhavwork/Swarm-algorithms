import sounddevice as sd
import numpy as np
import queue
import os
import math

try:
    from scipy.signal import resample_poly
except Exception:  # scipy may be unavailable on minimal installs
    resample_poly = None

# -----------------------------
# MIC NODE CONFIGURATION
# -----------------------------
SAMPLE_RATE = 16000  # Target rate for downstream ASR
CHANNELS = 1
FRAME_DURATION = 0.03

# Capture rate can differ from target (common on RPi audio stacks)
CAPTURE_RATE = None
FRAME_SIZE = None

_audio_queue = queue.Queue()

def _parse_device(value: str):
    if value is None or value == "":
        return None
    # Accept either numeric index or a substring/name understood by PortAudio.
    try:
        return int(value)
    except ValueError:
        return value


def _choose_capture_rate(device, target_rate: int) -> int:
    rate_env = os.environ.get("MIC_CAPTURE_RATE")
    if rate_env not in (None, ""):
        return int(float(rate_env))

    try:
        info = sd.query_devices(device, kind="input")
        default_sr = info.get("default_samplerate")
        if default_sr:
            return int(float(default_sr))
    except Exception:
        pass

    return target_rate


def _resample(audio: np.ndarray, src_rate: int, dst_rate: int) -> np.ndarray:
    if src_rate == dst_rate:
        return audio

    if resample_poly is None:
        # Fallback: linear interpolation (works, lower quality than polyphase)
        src_len = audio.shape[0]
        dst_len = int(round(src_len * (dst_rate / float(src_rate))))
        if dst_len <= 0:
            return np.zeros((0,), dtype=np.float32)
        x_src = np.linspace(0.0, 1.0, num=src_len, endpoint=False)
        x_dst = np.linspace(0.0, 1.0, num=dst_len, endpoint=False)
        return np.interp(x_dst, x_src, audio).astype(np.float32)

    g = math.gcd(src_rate, dst_rate)
    up = dst_rate // g
    down = src_rate // g
    return resample_poly(audio, up, down).astype(np.float32, copy=False)

def _audio_callback(indata, frames, time_info, status):
    if status:
        print(status, flush=True)
    _audio_queue.put(indata.copy())

# -----------------------------
# START MIC STREAM (ONCE)
# -----------------------------

_device = _parse_device(os.environ.get("MIC_DEVICE"))

CAPTURE_RATE = _choose_capture_rate(_device, SAMPLE_RATE)
FRAME_SIZE = int(CAPTURE_RATE * FRAME_DURATION)

_stream = sd.InputStream(
    samplerate=CAPTURE_RATE,
    channels=CHANNELS,
    blocksize=FRAME_SIZE,
    device=_device,
    callback=_audio_callback
)
_stream.start()

try:
    dev_info = sd.query_devices(_stream.device)
    dev_name = dev_info.get("name", str(_stream.device))
except Exception:
    dev_name = str(_stream.device)

print(
    f"🎙️ MIC STREAM STARTED (device={dev_name}, capture_rate={CAPTURE_RATE}Hz -> asr_rate={SAMPLE_RATE}Hz)",
    flush=True,
)

# -----------------------------
# PUBLIC API (THIS WAS MISSING)
# -----------------------------
def get_audio_frame():
    if _audio_queue.empty():
        return None

    raw_audio = _audio_queue.get()

    # Ensure mono float32
    raw_audio = np.asarray(raw_audio, dtype=np.float32)
    raw_audio = raw_audio.reshape(-1)

    # Optional gain (avoid extreme amplification that causes clipping/distortion)
    gain = float(os.environ.get("MIC_GAIN", "1.0"))
    if gain != 1.0:
        raw_audio = raw_audio * gain

    # Soft-clip to keep downstream PCM16 conversion safe
    raw_audio = np.clip(raw_audio, -1.0, 1.0)

    # Resample to ASR target rate
    raw_audio = _resample(raw_audio, CAPTURE_RATE, SAMPLE_RATE)
    return raw_audio

