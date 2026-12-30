"""Generate the title once so preview and final render use the same read."""
import os
import subprocess
from pathlib import Path

import httpx

from backend.video.comedy import CACHE, digest


def deadpan(title, key):
    title = " ".join(title.split())
    if not title:
        raise ValueError("Masukkan judul intro terlebih dahulu.")
    settings = dict(
        model="gpt-4o-mini-tts", voice="echo", speed=1.15, input=title, response_format="wav",
        instructions=(
            "Read only the title verbatim in casual native Indonesian, like a young man in his "
            "early twenties talking to friends. Use a light, clear, slightly higher male register, "
            "with dry deadpan humor. Speak briskly in one connected phrase with minimal pitch "
            "variation. No bassy announcer voice, pauses between words, laughter or extra words."
        ),
    )
    target = CACHE / (digest("intro-youth-v1", settings)[:32] + ".wav")
    if target.is_file():
        target.touch()
        return target
    if not key:
        raise ValueError("API key OpenAI belum tersedia. Pilih narasi macOS atau matikan narasi.")
    try:
        response = httpx.post("https://api.openai.com/v1/audio/speech", json=settings,
                              headers={"Authorization": "Bearer " + key}, timeout=45)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        code = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else "koneksi"
        raise ValueError(f"Narasi AI gagal ({code}). Periksa akses OpenAI atau pilih narasi macOS.") from None
    work = Path(os.environ["CLIP_JOB_DIR"])
    output = work / "deadpan.wav"
    # Repack streaming WAV headers and keep the title audible over phone speakers.
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "wav", "-i", "pipe:0",
         "-af", "areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-53dB:start_silence=0.08,areverse,loudnorm=I=-17:TP=-2:LRA=7", "-ar", "48000", "-ac", "1", str(output)],
        input=response.content, capture_output=True, timeout=20,
    )
    if result.returncode or output.stat().st_size < 12000:
        raise ValueError("Audio narasi tidak dapat dibaca. Coba lagi.")
    output.replace(target)
    return target


REFERENCE = CACHE.parent / "intro-mount-sumbing.wav"


def meme_intro(title, key):
    """Reuse the local recording only for its exact line. Shape other titles locally."""
    title = " ".join(title.split())
    if title.casefold() == "windah mount sumbing":
        if not REFERENCE.is_file():
            raise ValueError("Rekaman referensi tidak tersedia. Pilih suara Pemuda datar.")
        return REFERENCE
    target = CACHE / (digest("meme-contour-v1", title)[:32] + ".wav")
    if target.is_file():
        target.touch()
        return target
    source = deadpan(title, key)
    output = Path(os.environ["CLIP_JOB_DIR"]) / "meme.wav"
    shape_meme(source, output)
    output.replace(target)
    return target


def shape_meme(source, output):
    import numpy as np
    import parselmouth as pm
    from parselmouth.praat import call

    speech = pm.Sound(str(source))
    rate = 48000
    samples = speech.values.mean(axis=0)
    active = np.flatnonzero(np.abs(samples) > .005)
    if len(active) < 100:
        raise ValueError("Judul tidak terdengar. Coba judul lain.")
    samples = samples[max(0,active[0]-480):active[-1]+960]
    # A small formant lift followed by PSOLA for independent pitch and length.
    snd = pm.Sound(samples, sampling_frequency=rate*1.10)
    manipulation = call(snd, "To Manipulation", .01, 70, 380)
    pitch = call(manipulation, "Extract pitch tier")
    count = call(pitch, "Get number of points")
    if count < 2:
        raise ValueError("Nada tidak terbaca. Coba preset Pemuda datar.")
    # Smoothed F0 landmarks from the voiced section at 0.19–1.35 s.
    contour = [145, 191, 224, 242, 220, 216, 204, 158, 126, 110, 86]
    times = np.linspace(0, 1, len(contour))
    new_pitch = call("Create PitchTier", "meme", 0, snd.duration)
    for i in range(1, count+1):
        t = call(pitch, "Get time from index", i)
        original = call(pitch, "Get value at index", i)
        hz = np.interp(t/snd.duration, times, contour)
        call(new_pitch, "Add point", t, hz*np.clip((original/140)**.18,.94,1.06))
    call([new_pitch, manipulation], "Replace pitch tier")
    duration = call(manipulation, "Extract duration tier")
    call(duration, "Add point", snd.duration/2, 1.10*1.15/1.58)
    call([duration, manipulation], "Replace duration tier")
    shaped = call(manipulation, "Get resynthesis (overlap-add)").resample(rate, 30)
    data = shaped.values[0]
    data *= min(.30/max(.001,np.max(np.abs(data))), .047/max(.001,np.std(data)))
    result = np.pad(data, (round(rate*.19),round(rate*.65)))
    pm.Sound(result, sampling_frequency=rate).save(str(output),"WAV")
