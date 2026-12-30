"""One bounded tracking pass. The caller keeps a static crop if detection fails."""
import json
import sys


def track(path, position, preset):
    from backend.video.face_track import analyze_clip
    result = analyze_clip(path)
    box = None
    # Avoid a second pass over high-frame-rate footage when dense tracking suffices.
    if preset in ("pip_corner", "split_top_cam") or not result or result.get("face_coverage", 0) < .2:
        from backend.video_engine import detect_speaker_face_box
        box = detect_speaker_face_box(path, facecam_position=position, streamer_preset=preset)
    return box, result


if __name__ == "__main__":
    stream = sys.stdout
    sys.stdout = sys.stderr
    print(json.dumps(track(*sys.argv[1:]), default=float), file=stream)
