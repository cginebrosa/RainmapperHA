"""Private, sequential whisper.cpp reader for the loopback map preview only."""
import base64
import json
from pathlib import Path
import sys

import numpy as np
from pywhispercpp.model import Model


RATE = 16000
MAX_BYTES = 12 * RATE * 2
MAX_LINE = MAX_BYTES * 4 // 3 + 256


def transcribe(model, data):
    if data["lang"] not in ("es", "ca", "en"):
        raise ValueError("language")
    raw = base64.b64decode(data["pcm"], validate=True)
    if not RATE // 2 <= len(raw) <= MAX_BYTES or len(raw) % 2:
        raise ValueError("duration")
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768
    if np.max(np.abs(samples)) < .01:
        return ""
    # Short, fixed vocabulary for the map demo. Never carry over user speech.
    vocabulary = "Manresa, Vic, Berga, Girona, Barcelona. Camagrocs, rovellons, ceps."
    if data["lang"] == "ca":
        vocabulary += " Avui, demà, demà passat. Buscar camagrocs al bosc."
    segments = model.transcribe(samples, language=data["lang"], initial_prompt=vocabulary)
    text = " ".join(segment.text.strip() for segment in segments).strip()
    return text if len(text) <= 320 else ""


def main():
    path = Path(sys.argv[1]).resolve(strict=True)
    model = Model(str(path), context_params={"use_gpu": False}, n_threads=4,
                  no_context=True, single_segment=True, print_progress=False,
                  print_realtime=False, print_timestamps=False,
                  redirect_whispercpp_logs_to=None)
    while line := sys.stdin.buffer.readline(MAX_LINE + 1):
        if len(line) > MAX_LINE:
            return 1
        data = json.loads(line)
        try:
            result = {"text": transcribe(model, data)}
        except (ValueError, KeyError, TypeError, RuntimeError):
            result = {"error": "transcription_failed"}
        print(json.dumps({"id": data["id"], **result}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
