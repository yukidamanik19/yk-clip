"""Compute preview keyframes from the same clip slice and detector used by export."""
import json
import os
from pathlib import Path
import sys


def timeline(path, position, preserve_pause):
    from backend.video_engine import get_video_file_metadata
    from backend.video.track_worker import track
    from backend.video.audio_snap import find_pause_trims
    meta = get_video_file_metadata(path)
    offset = 0
    if not preserve_pause and os.getenv("CHEATCLIP_AUDIO_SNAP", "1").strip() != "0":
        offset, _ = find_pause_trims(path)
    box, result = track(path, position, "none")
    result = result or {}
    keys = result.get("keyframes", []) if result.get("face_coverage", 0) >= .2 else []
    if offset and keys:
        before = [x for t, x in keys if t <= offset]
        keys = [(round(t - offset, 3), x) for t, x in keys if t > offset]
        if before:
            keys.insert(0, (0, before[-1]))
    return dict(width=meta["width"], height=meta["height"], offset=offset, keys=keys, box=box)


if __name__ == "__main__":
    stream = sys.stdout
    sys.stdout = sys.stderr
    from backend.video_engine import download_clip_segment
    source, start, end, position, preserve, cookies = json.load(sys.stdin)
    dest = Path(os.environ["CLIP_JOB_DIR"]) / "preview.mp4"
    path = download_clip_segment(source, start, end, str(dest), cookies)
    print(json.dumps(timeline(path, position, preserve), default=float), file=stream)
