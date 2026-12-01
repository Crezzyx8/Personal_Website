"""Browser-free motion graphics renderer for local FFmpeg + Pillow."""
import math
import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

W, H, FPS = 720, 1280, 24


def available():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


@lru_cache(maxsize=64)
def font(size, bold=False):
    from PIL import ImageFont
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    candidates = [windows / ("arialbd.ttf" if bold else "arial.ttf"),
                  Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")]
    for path in candidates:
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


def wrap(draw, text, f, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=f) > width and line:
            lines.append(line)
            line = word
        else:
            line = trial
        while draw.textlength(line, font=f) > width and len(line) > 1:
            cut = len(line) - 1
            while cut > 1 and draw.textlength(line[:cut], font=f) > width:
                cut -= 1
            lines.append(line[:cut])
            line = line[cut:]
    if line:
        lines.append(line)
    return lines


def text_block(draw, x, y, text, width, height, size, color, bold=True):
    while size > 14:
        f = font(size, bold)
        lines = wrap(draw, text, f, width)
        step = int(size * 1.24)
        if len(lines) * step <= height:
            break
        size -= 2
    for i, line in enumerate(lines[:max(1, height // step)]):
        draw.text((x, y + i * step), line, font=f, fill=color, anchor="lt")


def avatar(draw, x, y, f, accent):
    # Original flat presenter, drawn from simple shapes; no external images.
    y += round(math.sin(f / 14) * 3)
    def r(box, fill, rad=9, outline=None, width=1):
        draw.rounded_rectangle(tuple(v + (x if i % 2 == 0 else y) for i, v in enumerate(box)),
                               rad, fill=fill, outline=outline, width=width)
    def ell(box, fill):
        draw.ellipse(tuple(v + (x if i % 2 == 0 else y) for i, v in enumerate(box)), fill=fill)
    def line(points, fill, width):
        draw.line([(px+x, py+y) for px, py in points], fill=fill, width=width, joint="curve")
    dark = "#223437"
    skin = "#eabb99"
    r((26, 180, 214, 304), "#247859", 32, dark, 3)
    r((95, 153, 145, 205), "#dca580", 17)
    r((65, 35, 177, 177), skin, 44, dark, 2)
    for box in [(58, 29, 104, 83), (79, 15, 125, 70), (112, 16, 157, 72), (139, 29, 182, 92)]:
        ell(box, dark)
    r((75, 94, 116, 126), skin, 10, dark, 3); r((128, 94, 169, 126), skin, 10, dark, 3)
    line([(116, 107), (128, 107)], dark, 3)
    if f % 93 < 3:
        line([(85, 111), (107, 111)], dark, 3); line([(137, 111), (160, 111)], dark, 3)
    else:
        ell((90, 104, 102, 118), dark); ell((142, 104, 154, 118), dark)
    line([(112, 145), (122, 151), (136, 145)], "#874b43", 3)
    r((32, 220, 102, 266), "#369e77", 18, dark, 2); r((84, 235, 123, 264), skin, 11)
    r((176, 205, 221, 260), "#369e77", 17, dark, 2)
    hand = round(math.sin(f/11)*4)
    r((202, 177+hand, 224, 216+hand), skin, 10, "#bb815e", 2)
    r((210, 154+hand, 221, 190+hand), skin, 5, "#bb815e", 2)
    r((143, 241, 178, 276), "#e3f3e8", 8)
    line([(151, 257), (158, 264), (170, 249)], "#247859", 3)


def render(folder, props):
    from PIL import Image, ImageDraw
    if not shutil.which("ffmpeg"):
        raise ValueError("FFmpeg belum tersedia.")
    dark = props["style"] == "dark"
    bg, ink, accent, soft, card, muted, border = (
        ("#101c1a", "#eef6ef", "#8df6c3", "#254b3e", "#192e29", "#a3c1b5", "#35504a") if dark else
        ("#f3f6ed", "#152f2a", "#19795f", "#dcebdd", "#ffffff", "#57746d", "#d4e0d4"))
    def base():
        im = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((38,55,90,107),13,fill=accent)
        d.text((64,81),"F.",font=font(25,True),fill=bg,anchor="mm")
        d.text((103,68),"FILBERT CONTENT STUDIO",font=font(20,True),fill=ink,anchor="lt")
        d.rounded_rectangle((38,119,682,125),3,fill=border)
        d.rounded_rectangle((38,808,682,1158),26,fill=soft)
        d.text((38,1202),props["title"][:60],font=font(15),fill=muted,anchor="lt")
        return im
    b = base()
    scenes = props["scenes"]
    total = props["duration"] * FPS
    per = total // len(scenes)
    output = folder / "silent.mp4"
    cmd = ["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24",
           "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast",
           "-threads","2","-crf","20","-pix_fmt","yuv420p",str(output)]
    with (folder / "fallback-render.log").open("wb") as log:
        proc = subprocess.Popen(cmd, cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log)
        try:
            for frame in range(total):
                idx=min(len(scenes)-1,frame//per)
                local=frame-idx*per
                sc=scenes[idx]
                im=b.copy(); d=ImageDraw.Draw(im)
                d.rounded_rectangle((38,119,38+max(2,round(644*frame/total)),125),3,fill=accent)
                d.text((682,70),f"{idx+1:02}/{len(scenes):02}",font=font(15,True),fill=muted,anchor="rt")
                offset=round(30*(1-min(1,local/12))**3)
                text_block(d,38,166+offset,sc["headline"],644,215,64,ink)
                d.rounded_rectangle((38,415,682,772),24,fill=card,outline=border,width=2)
                d.text((63,439),sc["visual"].replace("-"," ").upper(),font=font(17,True),fill=accent,anchor="lt")
                n=len(sc["points"])
                step=min(90,240//max(n,1))
                for j,point in enumerate(sc["points"]):
                    if local<4+j*5:
                        continue
                    y=481+j*step+round(24*(1-min(1,(local-4-j*5)/12))**3)
                    d.rounded_rectangle((62,y,658,y+step-8),14,fill=soft)
                    d.rounded_rectangle((75,y+12,113,y+50),9,fill=accent)
                    d.text((94,y+31),str(j+1),font=font(22,True),fill=bg,anchor="mm")
                    text_block(d,127,y+10,point,510,step-20,28,ink)
                avatar(d,51,833,frame,accent)
                d.text((328,849),"TIPS & UPDATE",font=font(15,True),fill=muted,anchor="lt")
                text_block(d,328,894,sc["caption"],316,225,34,ink)
                proc.stdin.write(im.tobytes())
            proc.stdin.close()
            if proc.wait(timeout=120):
                raise ValueError("FFmpeg fallback gagal merender video.")
        except Exception:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
            proc.kill()
            proc.wait()
            raise
