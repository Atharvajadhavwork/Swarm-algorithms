import numpy as np
from scipy.signal import butter, lfilter

# -----------------------------
# NOISE NODE CONFIGURATION
# -----------------------------
SAMPLE_RATE = 16000
HPF_CUTOFF = 150        # Increased slightly to better cut drone motor noise
NOISE_THRESHOLD = 0.02  # Adjusted for better silence detection

# -----------------------------
# HIGH-PASS FILTER
# -----------------------------
def high_pass_filter(signal, cutoff, fs, order=4):
    nyquist = 0.5 * fs
    normal_cutoff = cutoff / nyquist
    b, a = butter(order, normal_cutoff, btype='high', analog=False)
    return lfilter(b, a, signal)

# -----------------------------
# NOISE SUPPRESSION (Spectral Gate)
# -----------------------------
def suppress_noise(signal, threshold):
    # Create a copy so we don't modify the original buffer in-place unexpectedly
    processed_signal = signal.copy()
    processed_signal[np.abs(processed_signal) < threshold] = 0.0
    return processed_signal

# -----------------------------
# NOISE CONDITIONING NODE (MODIFIED)
# -----------------------------
def noise_node(raw_audio):
    """
    Applies filters to ensure the ASR receives clean speech.
    """
    if raw_audio is None or len(raw_audio) == 0:
        return raw_audio

    # 1. Apply High-Pass Filter to remove drone/electronics hum
    # (Removes frequencies below 150Hz)
    filtered_audio = high_pass_filter(raw_audio, HPF_CUTOFF, SAMPLE_RATE)

    # 2. Apply Noise Suppression to remove background hiss
    # (Sets very quiet sounds to zero)
    clean_audio = suppress_noise(filtered_audio, NOISE_THRESHOLD)

    return clean_audio