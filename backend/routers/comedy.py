"""Local-only, cancellable comedy timeline jobs. Asset IDs never accept paths."""
import asyncio
import json
import os
import re
import signal
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, ConfigDict

from backend.routers.media import _clip_source
from backend.video.comedy import CACHE, BUZZ

router = APIRouter(prefix="/api/comedy", tags=["Comedy"])
_gate = asyncio.Semaphore(1)
_jobs = {}


class Model(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)


class Options(Model):
    creator: str = Field(default="Windah", max_length=70)
    sourceTitle: str = Field(default="", max_length=350)
    minimum: float = Field(default=10, ge=2, le=60)
    target: float = Field(default=15, ge=2, le=60)
    maximum: float = Field(default=20, ge=2, le=60)
    ai: bool = True
    trim: bool = True
    punchline: bool = True
    hold: bool = True
    reorder: bool = True
    callback: bool = True
    captions: bool = True
    emoji: bool = True
    language: Literal["Indonesia","English"] = "Indonesia"
    mode: Literal["comedy","hybrid","dialogue"] = "comedy"
    title: str = Field(default="", max_length=100)
    intro: bool = True
    introSeconds: float = Field(default=2, ge=.5, le=8)
    narrate: bool = False
    narrator: Literal["mac","deadpan","meme"] = "mac"
    faceHeight: int = Field(default=47, ge=30, le=60)
    transition: bool = True
    gap: float = Field(default=.5, ge=.1, le=2)
    sound: Literal["buzz","silent","custom"] = "buzz"
    soundId: str = Field(default="", pattern="^([a-f0-9]{32})?$")
    last: bool = True
    volume: int = Field(default=75, ge=0, le=100)
    fps: Literal[30,60] = 30
    cpu: bool = False


class Clip(Model):
    start: float = Field(ge=0)
    end: float = Field(gt=0)
    title: str = Field(max_length=350)
    words: list[dict] | None = Field(default=None,max_length=3000)


class Row(Model):
    asset: str = Field(pattern="^[a-f0-9]{64}$")
    title: str = Field(max_length=350)
    start: float = Field(ge=0)
    end: float = Field(gt=0)
    caption: str = Field(default="",max_length=100)
    camera: Literal["auto","tl","tr","bl","br"] = "auto"
    zoom: float = Field(default=1,ge=.6,le=1.8)
    focus: int = Field(default=50,ge=0,le=100)
    why: str = Field(default="",max_length=250)


class Job(Model):
    action: Literal["plan","caption","export","intro"]
    videoId: str = Field(default="", max_length=300)
    clips: list[Clip] = Field(default_factory=list,max_length=50)
    rows: list[Row] = Field(default_factory=list,max_length=50)
    options: Options
    cookies: str | None = None


def local():
    if os.getenv("CLIP_LOCAL_MAC") != "1":
        raise HTTPException(404)


@router.get("/progress/{uid}")
async def progress(uid: str):
    local()
    path=_jobs.get(uid)
    try:
        return {"stage":path.read_text() if path and path.exists() else "Menunggu giliran"}
    except OSError:
        return {"stage":""}


@router.post("/job/{uid}")
async def job(uid: str, data: Job, request: Request):
    local()
    if not re.fullmatch(r"[a-zA-Z0-9-]{8,64}",uid) or uid in _jobs:
        raise HTTPException(400,"ID pekerjaan tidak valid")
    if not data.options.minimum<=data.options.target<=data.options.maximum:
        raise HTTPException(422,"Durasi harus berurutan dari minimum sampai maksimum.")
    payload=data.model_dump()
    if data.action=="plan":
        if not data.clips or any(not .5<=c.end-c.start<=300 for c in data.clips):
            raise HTTPException(422,"Pilih klip antara 0,5 detik dan 5 menit.")
        payload["source"]=_clip_source(data.videoId)
    elif data.action=="intro":
        payload["rows"]=[]
        payload["options"].update(intro=True,transition=False)
    elif not data.rows:
        raise HTTPException(422,"Timeline masih kosong.")
    needs_voice = (data.action in ("intro","export") and payload["options"]["intro"]
                   and data.options.narrate and data.options.narrator in ("deadpan","meme"))
    if needs_voice or (data.action in ("plan","caption") and data.options.ai):
        from backend.routers.analyze import _endpoint_key
        payload["key"]=_endpoint_key("https://api.openai.com/v1")
    CACHE.mkdir(mode=0o700,parents=True,exist_ok=True)
    async with _gate:
        if await request.is_disconnected():
            raise HTTPException(499)
        for file in CACHE.iterdir():
            if file.is_file() and file.stat().st_mtime < time.time()-86400:
                file.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(dir=CACHE) as folder:
            env={k:v for k,v in os.environ.items() if k!="OPENAI_API_KEY"}
            env.update(CLIP_JOB_DIR=folder, HF_HUB_OFFLINE="1")
            proc=await asyncio.create_subprocess_exec(sys.executable,"-m","backend.comedy_worker",
                env=env,start_new_session=True,stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
            _jobs[uid]=Path(folder)/"stage"
            task=asyncio.create_task(proc.communicate(json.dumps(payload).encode()))
            try:
                async with asyncio.timeout(600+300*len(data.clips)+90*len(data.rows)):
                    while not task.done():
                        await asyncio.wait([task],timeout=.35)
                        if await request.is_disconnected():
                            raise HTTPException(499)
                    output,_=task.result()
                    if proc.returncode:
                        raise HTTPException(500,"Proses berhenti. Coba ulangi dengan CPU.")
                    result=json.loads(output)
                    if "error" in result:
                        raise HTTPException(422,result["error"])
                    return result
            except TimeoutError:
                raise HTTPException(504,"Batas waktu kompilasi terlampaui.")
            finally:
                _jobs.pop(uid,None)
                if proc.returncode is None:
                    try:
                        os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    await proc.wait()
                await asyncio.gather(task,return_exceptions=True)


@router.get("/file/{token}")
def media(token: str, download: bool=False):
    local()
    if token=="buzz":
        path=BUZZ
    elif re.fullmatch("[a-f0-9]{32}",token):
        path=CACHE/(token+".wav")
    elif re.fullmatch("[a-f0-9]{64}",token):
        path=CACHE/(token+".mp4")
    else:
        raise HTTPException(404)
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path,media_type="audio/wav" if path.suffix==".wav" else "video/mp4",
                        filename="Comedy-Compilation.mp4" if download else None)


@router.post("/sound")
async def sound(file: UploadFile):
    local()
    raw=await file.read(8_000_001)
    if len(raw)>8_000_000:
        raise HTTPException(413,"Maksimum 8 MB.")
    token=uuid.uuid4().hex
    CACHE.mkdir(parents=True,exist_ok=True)
    path=CACHE/(token+".wav")
    proc=await asyncio.create_subprocess_exec("ffmpeg","-v","error","-protocol_whitelist","pipe",
        "-i","pipe:0","-vn","-t","2","-ar","48000","-ac","1",str(path),
        stdin=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
    try:
        await asyncio.wait_for(proc.communicate(raw),timeout=15)
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
    if proc.returncode or not path.exists():
        raise HTTPException(422,"Audio tidak dapat dibaca.")
    return {"token":token}
