"""Render original Remotion motion graphics and optional local speech.
All process arguments are fixed; model output is JSON props, never executable code.
"""
import json
import logging
import math
import os
import shutil
import subprocess
import sys
import wave
from array import array
from pathlib import Path

import content_fallback


def run(args, cwd, timeout=900):
    return subprocess.run([str(arg) for arg in args], cwd=cwd, check=True,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout).stdout


def music(path, duration):
    rate = 22050
    beat = 60 / 112
    samples = array("h")
    for index in range(round(rate * duration)):
        t = index / rate
        phase = t % beat
        note = (55, 65.406, 73.416, 65.406)[int(t / (beat * 4)) % 4]
        value = .12 * math.sin(2 * math.pi * 54 * phase) * math.exp(-16 * phase)
        value += .05 * math.sin(2 * math.pi * note * phase) * math.exp(-5 * phase)
        value += .023 * math.sin(2 * math.pi * 659.25 * phase) * math.exp(-18 * phase)
        value *= min(1, t / .15, max(0, (duration-t) / .45))
        samples.append(round(value * 32767))
    if sys.byteorder != "little":
        samples.byteswap()
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(samples.tobytes())


def local_voice(folder, language, scenes, duration):
    # Windows built-in offline speech only; skip if a matching installed voice
    # does not exist. Never send text to a paid or cloud speech service.
    if sys.platform != "win32" or not shutil.which("powershell.exe"):
        return False
    payload = folder / "narration.json"
    payload.write_text(json.dumps({"language": language, "lines": [s["caption"] for s in scenes]},
                                  ensure_ascii=False), encoding="utf-8-sig")
    try:
        run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
             "-File", Path(__file__).with_name("local_voice.ps1"), "-JobFolder", folder], folder, 120)
        segment_duration = duration / len(scenes)
        entries = []
        for i in range(len(scenes)):
            path = folder / f"voice-{i}.wav"
            with wave.open(str(path), "rb") as stream:
                length = stream.getnframes() / stream.getframerate()
            rate = max(1, length / segment_duration * 1.03)
            # Avoid a rushed or unintelligible voice.
            if rate > 1.65:
                return False
            target = f"voice-fit-{i}.wav"
            run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", path.name,
                 "-af", f"atempo={rate:.4f},apad,atrim=duration={segment_duration}",
                 "-ar", "24000", "-ac", "1", target], folder, 30)
            entries.append(f"file '{target}'")
        (folder / "voice-list.txt").write_text("\n".join(entries), encoding="ascii")
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "1", "-i",
             "voice-list.txt", "-c:a", "pcm_s16le", "voice.wav"], folder, 60)
        return True
    except (OSError, ValueError, wave.Error, subprocess.SubprocessError):
        return False


def render_video(project, folder, script, brief):
    duration = brief["duration"]
    props = {"title": script["title"], "language": brief["language"], "style": brief["style"],
             "duration": duration, "scenes": script["scenes"]}
    props_file = folder / "props.json"
    props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    # CLI directly via node works on Windows without PowerShell npm wrappers.
    cli = project / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
    args = ["node", cli, "render", project / "src" / "content-video" / "index.jsx",
            "ContentVideo", folder / "silent.mp4", f"--props={props_file}",
            "--concurrency=2", "--codec=h264", "--log=error", "--overwrite"]
    browser = os.getenv("OFFICE_CHROME_PATH")
    if not browser and sys.platform == "win32":
        candidates = [Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google/Chrome/Application/chrome.exe",
                      Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Google/Chrome/Application/chrome.exe"]
        browser = next((str(path) for path in candidates if path.is_file()), None)
    if browser:
        args.append(f"--browser-executable={browser}")
    try:
        renderer = "remotion"
        try:
            if os.getenv("OFFICE_CONTENT_RENDERER") == "ffmpeg" or not cli.is_file():
                raise FileNotFoundError("Remotion disabled or not installed.")
            run(args, project, 1200)
        except (OSError, subprocess.SubprocessError) as render_error:
            if not content_fallback.available():
                raise render_error
            logging.getLogger(__name__).warning("Remotion unavailable; using local browser-free renderer (%s)", type(render_error).__name__)
            content_fallback.render(folder, props)
            renderer = "ffmpeg"
        music(folder / "music.wav", duration)
        spoken = local_voice(folder, brief["language"], script["scenes"], duration)
        mix = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", "silent.mp4", "-i", "music.wav"]
        if spoken:
            mix.extend(["-i", "voice.wav", "-filter_complex", "[1:a]volume=0.28[m];[m][2:a]amix=inputs=2:duration=longest[a]",
                        "-map", "0:v:0", "-map", "[a]"])
        else:
            mix.extend(["-map", "0:v:0", "-map", "1:a:0"])
        mix.extend(["-t", str(duration), "-c:v", "copy", "-c:a", "aac", "-movflags", "+faststart", "video.mp4"])
        run(mix, folder, 120)
        metadata = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                   "-of", "json", "video.mp4"], folder, 30))
        video = next(item for item in metadata["streams"] if item["codec_type"] == "video")
        if ((video["width"], video["height"]) != (720, 1280)
                or abs(float(metadata["format"]["duration"]) - duration) > 1
                or not any(item["codec_type"] == "audio" for item in metadata["streams"])):
            raise ValueError("Video tidak lolos QA resolusi, durasi atau audio.")
        run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", "video.mp4", "-f", "null", "-"], folder, 120)
        return {"audio_mode": "local_voice" if spoken else "music_only", "renderer": renderer}
    except (OSError, KeyError, StopIteration, subprocess.SubprocessError) as error:
        if isinstance(error, subprocess.CalledProcessError):
            logging.getLogger(__name__).warning("Video render subprocess failed: %s", (error.stderr or "")[-1500:])
        raise ValueError("Render gagal. Cek Node, Remotion, Chrome, dan FFmpeg pada worker.") from error
