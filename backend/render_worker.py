"""Run one local render in its own process group so cancellation reaches native code."""
import asyncio
import functools
import inspect
import json
import os
import signal
import sys
import tempfile
import time


def render_progress(status, duration):
    started = time.monotonic()
    static = False

    def stage(name):
        nonlocal started, static
        started = time.monotonic()
        static |= name == "static"
        status.update(current_step=3, total_steps=4, step_progress=0, eta_sec=0, progress_percent=50,
                      step_name={"tracking": "Pelacakan wajah", "static": "Crop statis"}.get(name, name),
                      step_detail="Menganalisis posisi wajah…" if name == "tracking" else "Menyiapkan encoder…")

    def progress(frac):
        if frac >= 1:
            status.update(current_step=4, step_name="Finalisasi", progress_percent=99,
                          step_progress=0, eta_sec=0, step_detail="Memeriksa berkas MP4…")
            return
        elapsed = time.monotonic() - started
        detail = f"{frac * duration:.1f} / {duration:.1f} dtk"
        if frac > 0 and elapsed >= 1:
            status["eta_sec"] = max(1, round(elapsed * (1 - frac) / frac))
        if static:
            detail += " · crop statis"
        status.update(step_progress=int(frac * 100), progress_percent=int(50 + 48 * frac),
                      step_detail=detail)

    stage("Persiapan render")
    return stage, progress


def supervised(fn):
    @functools.wraps(fn)
    async def run(*args, **kwargs):
        if sys.platform != "darwin" or os.getenv("CLIP_LOCAL_MAC") != "1":
            return await fn(*args, **kwargs)
        from backend.services import render_service as service
        params = inspect.signature(fn).bind(*args, **kwargs).arguments
        batch_id = params["batch_id"]
        status = service.RENDER_BATCHES[batch_id]["clips"][params.get("idx", 0)]
        if service.is_batch_cancelled(batch_id):
            return
        params["settings"] = params["settings"].model_dump(mode="json")
        try:
            await supervise(params, status, lambda: service.is_batch_cancelled(batch_id))
        except Exception as exc:
            if not service.is_batch_cancelled(batch_id):
                status.update(status="error", error=str(exc), error_message=str(exc))
    return run


async def supervise(params, status, cancelled):
    payload = json.dumps([params, status]).encode()
    from backend.config import EXPORTS_DIR
    EXPORTS_DIR.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix=".clip-job-", dir=EXPORTS_DIR) as scratch:
        await _watch(payload, status, cancelled, scratch)


async def _watch(payload, status, cancelled, scratch):
    env = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
    env["CLIP_JOB_DIR"] = scratch
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "backend.render_worker", start_new_session=True,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        env=env,
        limit=1024 * 1024)
    try:
        async with asyncio.timeout(20):
            proc.stdin.write(payload)
            await proc.stdin.drain()
            proc.stdin.close()
        phase = None
        while not cancelled():
            key = status.get("status"), status.get("step_name")
            if key != phase:
                phase = key
                seconds = {"pending": 30, "downloading": 600, "transcribing": 600,
                           "rendering": 1800, "completed": 20, "error": 20}.get(key[0], 60)
                seconds = {"Pelacakan wajah": 135, "Finalisasi": 60}.get(key[1], seconds)
                deadline = time.monotonic() + seconds
            async with asyncio.timeout(deadline - time.monotonic()):
                line = await proc.stdout.readline()
                if not line:
                    code = await proc.wait()
                    if code or status.get("status") not in ("completed", "error", "cancelled"):
                        raise RuntimeError(f"Proses render berhenti ({code}). Silakan coba lagi.")
                    return
            if line.startswith(b"STATUS ") and not cancelled():
                status.update(json.loads(line[7:]))
    except TimeoutError:
        raise RuntimeError(f"Batas waktu tahap {status.get('step_name') or status.get('status')} terlampaui.")
    finally:
        if proc.returncode is None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await proc.wait()


async def main():
    stream = sys.stdout
    sys.stdout = sys.stderr
    params, status = json.load(sys.stdin)
    from backend.services import render_service as service
    params["settings"] = service.RenderSettingsModel(**params["settings"])
    idx = params.get("idx", 0)
    service.RENDER_BATCHES[params["batch_id"]] = {"clips": [None] * idx + [status]}
    fn = service.render_single_batch_clip if "idx" in params else service.render_merged_batch_clips
    job = asyncio.create_task(fn.__wrapped__(**params))
    previous = None
    while True:
        await asyncio.wait([job], timeout=.2)
        message = json.dumps(status.copy())
        if message != previous:
            print("STATUS", message, file=stream, flush=True)
            previous = message
        if job.done():
            await job
            return


if __name__ == "__main__":
    asyncio.run(main())
