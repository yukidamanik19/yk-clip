"""Bounded frame sampling for local creator analysis."""
import subprocess
import sys
import tempfile
import time
import re
from pathlib import Path
import numpy as np
import cv2
from backend.services import studio_store as store

REGIONS = {"tl": (0,0), "tr": (320,0), "bl": (0,180), "br": (320,180)}
SIGNALS = ("jawOpen","mouthSmileLeft","mouthSmileRight","eyeWideLeft","eyeWideRight",
           "browInnerUp","eyeLookOutLeft","eyeLookInLeft","mouthPucker","browDownLeft")


def preview(video_id, cookies=None):
    """Fetch a bounded, low resolution YouTube preview only when explicitly enabled."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        return None
    directory = store.ROOT / "preview"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = directory / (video_id + ".mp4")
    for old in directory.glob("*.mp4"):
        if old.stat().st_mtime < time.time()-7*86400:
            old.unlink(missing_ok=True)
    if target.exists():
        return target
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        out = Path(tmp) / "video.mp4"
        cmd = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-playlist",
               "--max-filesize", "400M", "--retries", "1", "--socket-timeout", "15",
               "-f", "best[height<=480]/bestvideo[height<=480]", "-o", str(out)]
        if cookies and "Netscape" in cookies:
            jar = Path(tmp) / "cookies.txt"
            jar.write_text(cookies)
            cmd.extend(["--cookies",str(jar)])
        cmd.append("https://www.youtube.com/watch?v=" + video_id)
        if subprocess.run(cmd, capture_output=True, timeout=300).returncode == 0 and out.exists():
            out.replace(target)
            return target


def detect(detector, frame, region):
    import mediapipe as mp
    if region in REGIONS:
        x,y = REGIONS[region]
        roi = frame[y:y+180,x:x+320]
    else:
        roi = frame
    result = detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB,
                                        data=cv2.cvtColor(roi,cv2.COLOR_BGR2RGB)))
    if not result.face_blendshapes:
        return None
    scores = {v.category_name:v.score for v in result.face_blendshapes[0]}
    return np.array([scores.get(s,0.) for s in SIGNALS])


def frames(path, start, end):
    cmd = ["ffmpeg","-v","error","-nostdin","-ss",str(start),"-i",str(path),
           "-t",str(end-start),"-an","-vf","fps=1,scale=640:360","-pix_fmt","bgr24","-f","rawvideo","-"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
        try:
            while True:
                raw = proc.stdout.read(640*360*3)
                if len(raw) != 640*360*3:
                    break
                yield np.frombuffer(raw,np.uint8).reshape(360,640,3)
        finally:
            if proc.poll() is None:
                proc.kill()


def scan(path, start, end, region, source_id):
    first = store.digest("faces-v2",source_id,start,min(end,start+120),region)
    if end-start<=120:
        cached = store.read("faces",first)
        if cached is not None:
            return cached,1
    import mediapipe as mp
    vision = mp.tasks.vision
    opts = vision.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(
        model_asset_path=str(store.ROOT / "face.task")), output_face_blendshapes=True,
        min_face_detection_confidence=0.42)
    records, reused = [], 0
    active = region if region != "auto" else "full"
    with vision.FaceLandmarker.create_from_options(opts) as detector:
        while start < end:
            stop = min(end, start+120)
            key = store.digest("faces-v2",source_id,start,stop,region)
            block = store.read("faces",key)
            if block is None:
                block = []
                prev = last = None
                for i,frame in enumerate(frames(path,start,stop)):
                    gray = cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),(80,45))
                    change = float(cv2.absdiff(gray,prev).mean())/100 if prev is not None else 0
                    prev = gray
                    values = detect(detector,frame,active)
                    if region == "auto" and values is None and i%3 == 0:
                        for r in [*REGIONS,"full"]:
                            if r == active:
                                continue
                            values = detect(detector,frame,r)
                            if values is not None:
                                active, last = r, None
                                break
                    motion = float(np.max(np.abs(values-last))) if values is not None and last is not None else 0
                    last = values
                    block.append([start+i+0.5,round(change,3),round(motion,3),active if values is not None else ""])
                if not block and stop-start >= 1:
                    raise ValueError("No frames decoded")
                if len(block) >= int(stop-start):
                    store.save("faces",key,block)
            else:
                reused += 1
            records.extend(block)
            start = stop
    return records,reused


def storyboard(path, times, region):
    rows = []
    cap = cv2.VideoCapture(str(path))
    try:
        for sec in times:
            cap.set(cv2.CAP_PROP_POS_MSEC,sec*1000)
            ok,frame = cap.read()
            if not ok:
                continue
            scene = cv2.resize(frame,(416,234))
            if region in REGIONS:
                x,y = REGIONS[region]
                tile = cv2.resize(frame,(640,360))[y:y+180,x:x+320]
                scene = np.hstack((scene,cv2.resize(tile,(320,234))))
            cv2.rectangle(scene,(0,0),(100,24),(0,0,0),-1)
            cv2.putText(scene,f"{sec:.1f}s",(4,18),0,0.5,(255,255,255),1)
            rows.append(scene)
    finally:
        cap.release()
    if len(rows)<2:
        raise ValueError("Insufficient frames")
    return cv2.imencode(".jpg",np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,78])[1].tobytes()
