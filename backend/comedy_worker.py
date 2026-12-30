"""Isolate model inference, slicers, and encoders in the same cancellable process group."""
import json
import os
import sys
from pathlib import Path


def main(payload):
    from backend.video.comedy import prepare, plan, polish
    from backend.video.comedy_export import compose
    key=payload.pop("key","")
    opts=payload["options"]
    stage=Path(os.environ["CLIP_JOB_DIR"])/"stage"
    def progress(text):
        stage.write_text(text)
    if payload["action"] in ("export","intro"):
        if opts["intro"] and opts["narrate"] and opts["narrator"] in ("deadpan","meme"):
            from backend.video.comedy_voice import deadpan, meme_intro
            progress("Menyiapkan suara intro")
            narrator = meme_intro if opts["narrator"]=="meme" else deadpan
            payload["voice_path"]=str(narrator(opts["title"],key))
        return compose(payload,progress)
    if payload["action"]=="caption":
        progress("Menulis ulang caption")
        rows=payload["rows"]
        if not polish(rows,opts,key):
            return {"error":"Koreksi caption tidak tersedia. Aktifkan OpenAI atau edit teks langsung."}
        return {"caption":rows[0]["caption"]}
    records=prepare(payload,progress)
    progress("Menentukan setup, punchline dan urutan")
    result=plan(records,opts,key)
    if opts["captions"] and opts["mode"]!="dialogue":
        progress("Menulis caption per momen")
        result["polished"]=polish(result["rows"],opts,key)
    return result


if __name__=="__main__":
    stream=sys.stdout
    sys.stdout=sys.stderr
    try:
        result=main(json.load(sys.stdin))
    except Exception as exc:
        message=str(exc)
        if not isinstance(exc,ValueError) or len(message)>180 or "http" in message:
            message="Proses gagal. Periksa sumber, cookies, audio transisi, atau coba encoder CPU."
        result={"error":message}
    print(json.dumps(result),file=stream,flush=True)
