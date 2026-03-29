import os
import time
import numpy as np
import sounddevice as sd

TARGET_RATE = 16000
CHANNELS = 1
FRAME_DURATION = 0.03
FRAME_SIZE = None


def parse_device(value: str):
    if value is None or value == "":
        return None
    try:
        return int(value)
    except ValueError:
        return value


def main():
    print("Available audio devices:")
    print(sd.query_devices())

    device = parse_device(os.environ.get("MIC_DEVICE"))
    print(f"\nUsing MIC_DEVICE={device!r} (set env var MIC_DEVICE to change)")

    # Choose capture sample rate
    rate_env = os.environ.get("MIC_CAPTURE_RATE")
    if rate_env not in (None, ""):
        capture_rate = int(float(rate_env))
    else:
        try:
            info = sd.query_devices(device, kind="input")
            capture_rate = int(float(info.get("default_samplerate", TARGET_RATE)))
        except Exception:
            capture_rate = TARGET_RATE

    global FRAME_SIZE
    FRAME_SIZE = int(capture_rate * FRAME_DURATION)
    print(f"Capture rate: {capture_rate}Hz (target ASR rate is typically {TARGET_RATE}Hz)\n")

    stats = {"frames": 0}

    def cb(indata, frames, time_info, status):
        if status:
            print(status, flush=True)
        audio = indata.reshape(-1).astype(np.float32, copy=False)
        rms = float(np.sqrt(np.mean(audio ** 2)))
        peak = float(np.max(np.abs(audio)))
        clipped = peak >= 0.99
        stats["frames"] += 1
        print(
            f"rms={rms:.4f} peak={peak:.4f} clipped={'YES' if clipped else 'no '} frames={stats['frames']}",
            end="\r",
            flush=True,
        )

    with sd.InputStream(
        samplerate=capture_rate,
        channels=CHANNELS,
        blocksize=FRAME_SIZE,
        device=device,
        callback=cb,
    ):
        print("Listening for 10 seconds... speak normally.")
        time.sleep(10)

    print("\nDone.")


if __name__ == "__main__":
    main()
