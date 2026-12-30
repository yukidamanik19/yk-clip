"""Local speech processing for Studio. Render audio never passes through these filters."""
import os
import subprocess
from pathlib import Path

import numpy as np

TURBO = Path(__file__).resolve().parents[2] / ".cache" / "whisper-turbo"


def _stage(name):
    if os.getenv("CLIP_JOB_DIR"):
        (Path(os.environ["CLIP_JOB_DIR"]) / "speech-stage").write_text(name)


def speech_audio(path, isolate):
    rate = 44100 if isolate else 16000
    channels = 2 if isolate else 1
    pcm = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vn",
                          "-ar", str(rate), "-ac", str(channels), "-f", "f32le", "-"],
                         capture_output=True, check=True, timeout=90).stdout
    audio = np.frombuffer(pcm, dtype=np.float32)
    if not isolate:
        return audio.copy()
    _stage("vocals")
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    from scipy.signal import resample_poly
    torch.set_num_threads(min(6, os.cpu_count() or 2))
    model = get_model("htdemucs")
    mix = torch.from_numpy(audio.copy()).view(-1, 2).T.contiguous()
    ref = mix.mean(0)
    scale = ref.std().clamp_min(1e-6)
    with torch.inference_mode():
        stems = apply_model(model, ((mix - ref.mean()) / scale)[None], shifts=0, overlap=.15,
                            device="cpu", progress=False)
        voice = stems[0, model.sources.index("vocals")].mean(0) * scale
    return resample_poly(voice.numpy(), 160, 441).astype(np.float32)


def recognize(path, isolate, language, terms):
    import mlx_whisper
    warnings = []
    try:
        audio = speech_audio(path, isolate)
    except Exception as exc:
        if not isolate:
            raise
        warnings.append(f"Pemisahan vokal gagal ({type(exc).__name__}), memakai audio asli.")
        audio = speech_audio(path, False)
        isolate = False
    if not (TURBO / "weights.safetensors").is_file():
        raise RuntimeError("Model Turbo belum terpasang")
    _stage("whisper")
    prompt = ", ".join(s.split("=")[-1].strip() for s in terms.split(","))
    options = dict(path_or_hf_repo=str(TURBO), language=None if language == "auto" else language,
                   word_timestamps=True, condition_on_previous_text=False, verbose=None,
                   temperature=0.0, initial_prompt=prompt[:400] or None)
    result = mlx_whisper.transcribe(audio, **options)
    words = []
    for segment in result["segments"]:
        if segment.get("no_speech_prob", 0) > .75 and segment.get("avg_logprob", 0) < -.65:
            continue
        for w in segment.get("words", []):
            start, end = w["start"], w["end"]
            region = audio[max(0, int(start * 16000) - 800):int(end * 16000) + 800]
            if not region.size or np.max(np.abs(region)) < .002:
                continue
            words.append(dict(word=w["word"].strip(), start=start, end=end))
    return {"words": words, "engine": "Whisper Large-v3 Turbo · MLX" + (" + Demucs" if isolate else ""),
            "warnings": warnings}


if __name__ == "__main__":
    import json
    import sys
    stream = sys.stdout
    sys.stdout = sys.stderr
    from backend.video_engine import download_clip_segment
    source, start, end, cookies, isolate, language, terms = json.load(sys.stdin)
    dest = Path(os.environ["CLIP_JOB_DIR"]) / "speech.mp4"
    _stage("slice")
    path = download_clip_segment(source, start, end, str(dest), cookies)
    print(json.dumps(recognize(path, isolate, language, terms), ensure_ascii=False), file=stream)
