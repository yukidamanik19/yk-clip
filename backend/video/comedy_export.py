"""One physical master for preview and download. All segments have identical stream layouts."""
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from backend.video.comedy import CACHE, BUZZ, metadata, digest
from backend.video_engine import (get_font, get_video_file_metadata, generate_ass_file,
                                  is_emoji_char, ACTIVE_ENCODER_NAME)


def label(path, text, intro=False):
    image = Image.new("RGBA", (1080,1920 if intro else 180), "black" if intro else (0,0,0,0))
    draw = ImageDraw.Draw(image)
    text = " ".join(text.replace("\ufe0f","").split())
    pieces = []
    for ch in text:
        if is_emoji_char(ch):
            pieces.append([True,ch])
        elif pieces and not pieces[-1][0]:
            pieces[-1][1] += ch
        else:
            pieces.append([False,ch])
    size = 70 if intro else 67
    while True:
        font=get_font("Inter" if intro else "Poppins",size)
        widths=[size if emoji else draw.textlength(s,font=font) for emoji,s in pieces]
        if sum(widths)<1000 or size<=14:
            break
        size-=2
    x=(1080-sum(widths))/2
    y=image.height//2
    for (emoji,s),w in zip(pieces,widths):
        if emoji:
            glyph=Image.new("RGBA",(96,96))
            ef=ImageFont.truetype("/System/Library/Fonts/Apple Color Emoji.ttc",96)
            ImageDraw.Draw(glyph).text((0,0),s,font=ef,embedded_color=True)
            image.alpha_composite(glyph.resize((size,size),Image.Resampling.LANCZOS),(int(x),y-size//2))
        else:
            if not intro:
                draw.text((x,y+4),s,anchor="lm",font=font,fill="black",stroke_width=6,stroke_fill="#000000bb")
            draw.text((x,y),s,anchor="lm",font=font,fill="white",stroke_width=1 if intro else 2,stroke_fill="white")
        x+=w
    image.save(path)


def run(cmd, cwd):
    r=subprocess.run(cmd,cwd=cwd,capture_output=True,timeout=360)
    if r.returncode:
        raise RuntimeError(r.stderr.decode(errors="replace")[-450:])


def camera_filter(meta, rec, row, height):
    iw,ih=meta["width"],meta["height"]
    face=rec.get("face") or {"cx":.87,"cy":.86,"h":.17}
    x,y=face["cx"],face["cy"]
    if row["camera"] != "auto":
        x=.13 if row["camera"].endswith("l") else .87
        y=.15 if row["camera"].startswith("t") else .85
    scale=row.get("zoom",1)
    h=min(ih,iw*height/1080,ih*max(.18,min(.56,face["h"]*2.05))/scale)
    w=int(h*1080/height)//2*2
    h=int(h)//2*2
    x=int(max(0,min(iw-w,iw*x-w/2)))//2*2
    y=int(max(0,min(ih-h,ih*y-h*.48)))//2*2
    lower=1920-height
    return (f"[0:v]setpts=PTS-STARTPTS,split[cam][game];"
            f"[cam]crop={w}:{h}:{x}:{y},scale=1080:{height}:flags=lanczos,setsar=1[top];"
            f"[game]scale=1080:{lower}:force_original_aspect_ratio=increase:force_divisible_by=2,"
            f"crop=1080:{lower}:(iw-ow)*{row.get('focus',50)/100:.4f}:(ih-oh)/2,setsar=1[bot];"
            "[top][bot]vstack=inputs=2[base]")


def compose(payload, progress):
    opts=payload["options"]
    rows=payload["rows"]
    work=Path(os.environ["CLIP_JOB_DIR"])
    fps=opts["fps"]
    height=round(opts["faceHeight"]*19.2/2)*2
    base=["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-y"]
    silence=["-f","lavfi","-i","anullsrc=r=48000:cl=stereo"]
    files=[]

    def encode(name, duration, inputs, graph, audio, volume=1):
        seconds=max(1,round(duration*fps))/fps
        fade=max(0,seconds-.012)
        graph+=f";[out]fps={fps},format=yuv420p,tpad=stop_mode=clone:stop_duration={seconds}[v]"
        graph+=(f";[{audio}:a]asetpts=PTS-STARTPTS,aresample=48000:async=1:first_pts=0,"
                f"aformat=channel_layouts=stereo,volume={volume},apad,atrim=duration={seconds},"
                f"afade=t=out:st={fade}:d=.012[a]").replace("d=.012","d=0.012")
        args=base+inputs+["-filter_complex",graph,"-map","[v]","-map","[a]","-t",str(seconds),
                         "-c:a","pcm_s16le","-ar","48000","-video_track_timescale","60000","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv"]
        if ACTIVE_ENCODER_NAME=="h264_videotoolbox" and not opts.get("cpu"):
            try:
                run(args+["-c:v","h264_videotoolbox","-b:v","9M","-bf","0",name],work)
                return
            except RuntimeError:
                # Switching codecs within a concatenated master can break playback.
                raise RuntimeError("VideoToolbox gagal. Pilih CPU di Comedy Director lalu ulangi.")
        run(args+["-c:v","libx264","-preset","veryfast","-crf","18","-bf","0",name],work)

    def card(name,seconds,png,voice=None,gain=1):
        audio=["-i",str(voice)] if voice else silence
        encode(name,seconds,["-loop","1","-framerate",str(fps),"-i",png]+audio,"[0:v]setsar=1[out]",1,gain)

    if opts["intro"]:
        progress("Membuat intro")
        label(work/"intro.png",opts["title"],True)
        voice=None
        meme = opts["narrate"] and opts.get("narrator")=="meme"
        if meme:
            voice=Path(payload["voice_path"])
        elif opts["narrate"] and opts.get("narrator")=="deadpan":
            # Preserve the cached performance and pitch while increasing 1.15x to 1.35x.
            voice=work/"fast-intro.wav"
            run(base+["-i",str(payload["voice_path"]),"-af",f"atempo={1.35/1.15}",str(voice)],work)
        elif opts["narrate"]:
            voice=work/"intro.aiff"
            run(["/usr/bin/say","-v","Damayanti","-r","185","-o",str(voice),"--",opts["title"]],work)
        length=opts["introSeconds"]
        if voice:
            length=max(length,float(subprocess.check_output(["ffprobe","-v","error","-show_entries",
                "format=duration","-of","csv=p=0",str(voice)],timeout=10))+(0 if meme else .22))
        card("intro.mov",length,"intro.png",voice)
        files.append("intro.mov")
    if opts["transition"] and (len(rows)>1 or opts["last"]):
        label(work/"black.png","",True)
        sound={"buzz":BUZZ,"silent":None,"custom":CACHE/(opts["soundId"]+".wav")}[opts["sound"]]
        if sound and not sound.exists():
            raise ValueError("Audio transisi tidak tersedia. Unggah ulang atau pilih senyap.")
        card("gap.mov",opts["gap"],"black.png",sound,opts["volume"]/100)
    for index,row in enumerate(rows):
        progress(f"Render {index+1}/{len(rows)} · {row['title']}")
        rec=metadata(row["asset"])
        raw=CACHE/(row["asset"]+".mp4")
        info=get_video_file_metadata(raw)
        a,b=row["start"],row["end"]
        if not 0<=a<b<=rec["duration"]+.01 or b-a<.4:
            raise ValueError("Periksa batas trim.")
        length=b-a
        graph=camera_filter(info,rec,row,height)
        inputs=["-ss",str(a),"-t",str(length),"-i",str(raw)]
        caption=row["caption"] if opts.get("captions",True) and opts["mode"]!="dialogue" else ""
        if not opts.get("emoji",True):
            caption="".join(c for c in caption if not is_emoji_char(c))
        label(work/"label.png", caption)
        inputs+=["-i","label.png"]
        graph+=f";[base][1:v]overlay=0:{height-107}:eof_action=repeat"
        if opts["mode"]!="comedy":
            words=[dict(w,start=max(0,w["start"]-a),end=min(length,w["end"]-a),reviewed=True)
                   for w in rec["words"] if w["end"]>a and w["start"]<b]
            if words:
                generate_ass_file(words,"viral_pop","Outfit",str(work/"sub.ass"),duration_seconds=length)
                graph+=",subtitles=sub.ass"
        graph+="[out]"
        if not info["has_audio"]:
            inputs+=silence
        name=f"take{index}.mov"
        encode(name,length,inputs,graph,0 if info["has_audio"] else 2)
        files.append(name)
        if opts["transition"] and (index+1<len(rows) or opts["last"]):
            files.append("gap.mov")
    progress("Mengemas MP4")
    (work/"list.txt").write_text("".join(f"file '{f}'\n" for f in files))
    run(base+["-f","concat","-safe","1","-i","list.txt","-c:v","copy","-c:a","aac","-b:a","192k",
              "-movflags","+faststart","master.mp4"],work)
    master=work/"master.mp4"
    duration=get_video_file_metadata(master)["duration"]
    token=digest("comedy-master",payload,os.urandom(8).hex())
    master.replace(CACHE/(token+".mp4"))
    return dict(token=token,duration=duration)
