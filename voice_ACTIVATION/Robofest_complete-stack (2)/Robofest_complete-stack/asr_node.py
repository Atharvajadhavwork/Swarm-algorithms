import json
import numpy as np
from vosk import Model, KaldiRecognizer
import os

SAMPLE_RATE = 16000
model = Model("vosk-model-small-en-us-0.15")
# INITIALIZE ONCE OUTSIDE THE FUNCTION
recognizer = KaldiRecognizer(model, SAMPLE_RATE)

_WHISPER_MODEL = None


def _get_whisper_model():
    global _WHISPER_MODEL
    if _WHISPER_MODEL is not None:
        return _WHISPER_MODEL

    try:
        from faster_whisper import WhisperModel
    except Exception:
        return None

    model_size = os.environ.get("WHISPER_MODEL", "tiny.en")
    compute_type = os.environ.get("WHISPER_COMPUTE_TYPE", "int8")
    device = os.environ.get("WHISPER_DEVICE", "cpu")
    _WHISPER_MODEL = WhisperModel(model_size, device=device, compute_type=compute_type)
    return _WHISPER_MODEL

def asr_node(audio):
    backend = os.environ.get("ASR_BACKEND", "vosk").strip().lower()

    if audio is None:
        return None

    # Ensure we have a 1-D float array in [-1, 1] before converting to PCM16.
    audio = np.asarray(audio)
    if audio.size == 0:
        return None

    # sounddevice returns shape (frames, channels); flatten to mono
    audio = audio.reshape(-1).astype(np.float32, copy=False)
    audio = np.clip(audio, -1.0, 1.0)

    # Convert float32 → int16 PCM
    pcm = (audio * 32767.0).astype(np.int16).tobytes()

    if backend == "whisper":
        whisper = _get_whisper_model()
        if whisper is None:
            # Whisper backend requested but not installed; fall back.
            backend = "vosk"
        else:
            # faster-whisper expects mono 16kHz float32
            segments, _info = whisper.transcribe(
                audio,
                language=os.environ.get("WHISPER_LANGUAGE", "en"),
                vad_filter=True,
            )
            text = " ".join(seg.text.strip() for seg in segments).strip()
            return text.lower() if text else None

    if recognizer.AcceptWaveform(pcm):
        result = json.loads(recognizer.Result())
        text = result.get("text", "").strip()
        if text:
            return text.lower()
        return None

    # Partial results use the "partial" field, not "text".
    result = json.loads(recognizer.PartialResult())
    partial = result.get("partial", "").strip()
    if partial and len(partial) >= 3:
        return partial.lower()
    return None