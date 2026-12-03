"""Original kinetic motion graphics; browser-free Pillow + FFmpeg renderer."""
import math
import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

W, H, FPS = 720, 1280, 24
ACCENTS = ("#c8f66d", "#b7a4ff", "#6ce8e2", "#ffc46c", "#ff95c2")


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
    paths = [windows / ("arialbd.ttf" if bold else "arial.ttf"),
             Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")]
    for path in paths:
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


def ease(t):
    return 1 - (1 - min(1, max(0, t))) ** 3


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


def text_block(draw, x, y, text, width, height, size, color, bold=True, center=False):
    while True:
        f = font(size, bold)
        lines = wrap(draw, text, f, width)
        step = int(size * 1.15)
        if len(lines) * step <= height or size <= 14:
            break
        size -= 2
    for i, line in enumerate(lines[:max(1, height // step)]):
        draw.text((x + width/2 if center else x, y + i * step), line,
                  font=f, fill=color, anchor="mt" if center else "lt")


@lru_cache(maxsize=10)
def background(dark, idx):
    from PIL import Image, ImageOps
    top = ("#172642", "#282045", "#143a3b", "#34292e", "#392339")[idx]
    bottom = "#0b111b"
    if not dark:
        top = ("#f0f6d9", "#ece5ff", "#dbf3ef", "#fff0d6", "#f8e0ed")[idx]
        bottom = "#f6f5f0"
    return ImageOps.colorize(Image.linear_gradient("L").resize((W, H)), top, bottom).convert("RGB")


def hero(draw, scene, local, frames, accent, dark):
    """Draw five distinct, animated graphic metaphors. No platform/owner logos."""
    progress = local / max(1, frames)
    scale = .58 + .42 * ease(local / 14)
    scale *= 1 + .055 * math.sin(local / 7)
    cx, cy = 360, 508 + 7 * math.sin(local/9)
    ink = "#10202a"
    line_color = "#314552" if dark else "#7f8994"

    def box(x, y, w, h, rad, fill, outline=None, stroke=1):
        draw.rounded_rectangle((cx+(x)*scale, cy+y*scale, cx+(x+w)*scale, cy+(y+h)*scale),
                               max(1, round(rad*scale)), fill=fill, outline=outline, width=max(1, round(stroke*scale)))

    def oval(x, y, w, h, fill=None, outline=None, stroke=1):
        draw.ellipse((cx+x*scale, cy+y*scale, cx+(x+w)*scale, cy+(y+h)*scale),
                     fill=fill, outline=outline, width=max(1, round(stroke*scale)))

    def line(points, color, width=7):
        draw.line([(cx+x*scale, cy+y*scale) for x,y in points], fill=color, width=max(1,round(width*scale)), joint="curve")

    def poly(points, color):
        draw.polygon([(cx+x*scale,cy+y*scale) for x,y in points], fill=color)

    # Orbiting accents and rings create continuous motion even between text transitions.
    for j in range(3):
        rad = 151 + 26*j + 7*math.sin(local/13+j)
        oval(-rad, -rad, 2*rad, 2*rad, outline=line_color, stroke=2)
    for j in range(5):
        a = local / 31 + j * math.tau / 5
        x, y = 202 * math.cos(a), 179 * math.sin(a)
        oval(x-5,y-5,10,10,fill=accent)
    if scene == "hook":
        oval(-125,-125,250,250,accent)
        # Dynamic arrow/bolt emphasizes the hook.
        poly([(-22,-104),(-89,15),(-12,15),(-33,103),(93,-36),(14,-36),(40,-104)],ink)
        for j in range(4):
            a = j*math.pi/2 + local/50
            x,y = 147*math.cos(a),147*math.sin(a)
            line([(x-10,y),(x+10,y)],accent,4); line([(x,y-10),(x,y+10)],accent,4)
    elif scene == "checklist":
        box(-125,-154,250,308,25,accent)
        box(-106,-132,212,264,18,"#ffffff")
        box(-66,-163,132,41,14,ink)
        for j in range(3):
            y = -79 + j*70
            box(-81,y,39,39,10,"#e1e7e8")
            if local >= 7+j*9:
                box(-81,y,39,39,10,accent)
                line([(-71,y+20),(-61,y+30),(-48,y+9)],ink,6)
            box(-26,y+8,91-j*10,12,6,ink)
            box(-26,y+26,63,7,3,"#a5b3b4")
    elif scene == "message":
        shift = 20 * (1-ease((local-5)/12))
        box(-174,-118,255,131,27,accent)
        poly([(-139,0),(-139,37),(-100,3)],accent)
        for j in range(3):
            oval(-137+50*j,-68,29,29,ink)
        box(-60+shift,23,234,125,26,"#ffffff")
        poly([(140+shift,140),(140+shift,180),(104+shift,140)],"#ffffff")
        for j in range(3):
            amt = max(.12, ease((local-11-6*j)/14))
            box(-34+shift,51+j*27,158*amt,9,4,ink)
    elif scene == "product":
        for j in (2,1,0):
            spread = ease((local-(2-j)*4)/13)
            x,y = -126+j*32*spread, -122-j*26*spread
            box(x,y,253,258,24,accent if j == 0 else "#ffffff", ink,3)
            if j == 0:
                box(x+28,y+31,57,57,15,ink)
                line([(x+43,y+58),(x+55,y+70),(x+72,y+47)],accent,6)
                for k in range(3):
                    box(x+29,y+114+k*35,192-k*23,13,6,ink)
    else:
        ripple = 16 * math.sin(local/6)
        oval(-145-ripple,-145-ripple,290+2*ripple,290+2*ripple,outline=accent,stroke=5)
        oval(-117,-117,234,234,accent)
        line([(-58,0),(53,0)],ink,21)
        line([(13,-47),(65,0),(13,47)],ink,21)
        for j in range(9):
            a = j * math.tau/9
            r = 154 + 34 * ((progress + j/9) % 1)
            x,y=r*math.cos(a),r*math.sin(a)
            oval(x-5,y-5,10,10,fill=accent)


def frame_image(props, frame, scene_frames):
    from PIL import ImageDraw
    dark = props["style"] == "dark"
    scenes = props["scenes"]
    idx, start = 0, 0
    while idx < len(scenes) - 1 and frame >= start + scene_frames[idx]:
        start += scene_frames[idx]
        idx += 1
    local = frame - start
    scene = scenes[idx]
    accent = ACCENTS[idx % len(ACCENTS)]
    ink = "#f9fbff" if dark else "#182331"
    plate = "#172231" if dark else "#ffffff"
    sub = "#b5c4d0" if dark else "#324b59"
    im = background(dark, idx).copy()
    d = ImageDraw.Draw(im)
    # Scene progress, intentionally no brand watermark, no footer.
    for j in range(len(scenes)):
        left = 54 + j*125
        d.rounded_rectangle((left,68,left+112,76),4,fill="#68737a" if dark else "#c8cdd0")
        if j < idx:
            fill = 112
        elif j == idx:
            fill = max(2, round(112 * local / scene_frames[idx]))
        else:
            fill = 0
        if fill:
            d.rounded_rectangle((left,68,left+fill,76),4,fill=accent if dark else "#243747")
    # Headline moves in quickly, then holds in a safe central zone.
    y = 122 + round(28 * (1-ease(local/12)))
    text_block(d,54,y,scene["headline"],612,166,75,ink,center=True)
    hero(d, scene["visual"], local, scene_frames[idx], accent, dark)
    # Staggered kinetic text cards, alternating entry direction.
    for j, point in enumerate(scene["points"]):
        if local < 4+j*5:
            continue
        a=ease((local-4-j*5)/11)
        dx=round((1-a)*110*(-1 if j%2==0 else 1))
        y=749+j*73
        d.rounded_rectangle((53+dx,y,667+dx,y+62),16,fill=plate)
        d.rounded_rectangle((66+dx,y+10,108+dx,y+52),12,fill=accent)
        d.text((87+dx,y+31),str(j+1),font=font(25,True),fill="#182331",anchor="mm")
        text_block(d,123+dx,y+13,point,525,40,29,ink)
    # High-contrast subtitle, always readable. The line above it animates with audio time.
    d.rounded_rectangle((54,989,666,1144),25,fill="#101923")
    d.rounded_rectangle((74,1006,74+max(3,round(572*min(1,local/max(1,scene_frames[idx])))),1013),4,fill=accent)
    text_block(d,83,1030,scene["caption"],554,100,38,"#ffffff",center=True)
    # Fast wipe at the beginning of a scene (only a few frames).
    if local < 7:
        width = round(104*(1-ease(local/7)))
        d.polygon([(0,80),(width,80),(max(0,width-35),1165),(0,1165)],fill=accent)
    return im


def render(folder, props):
    if not shutil.which("ffmpeg"):
        raise ValueError("FFmpeg belum tersedia.")
    total = props["duration"] * FPS
    scene_frames = props.get("scene_frames") or [total // len(props["scenes"])] * len(props["scenes"])
    scene_frames[-1] += total-sum(scene_frames)
    output = folder / "silent.mp4"
    cmd = ["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24",
           "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast",
           "-threads","2","-crf","20","-pix_fmt","yuv420p",str(output)]
    with (folder / "fallback-render.log").open("wb") as log:
        proc = subprocess.Popen(cmd, cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log)
        try:
            for frame in range(total):
                proc.stdin.write(frame_image(props, frame, scene_frames).tobytes())
            proc.stdin.close()
            if proc.wait(timeout=120):
                raise ValueError("FFmpeg fallback gagal merender video.")
        except Exception:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
            proc.kill()
            proc.wait()
            raise
