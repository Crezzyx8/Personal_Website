"""Render original animated ads with normalized music and optional offline speech."""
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
import content_voice

FPS = 24
logger = logging.getLogger(__name__)


def run(args, cwd, timeout=900):
    return subprocess.run([str(arg) for arg in args], cwd=cwd, check=True,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout).stdout


def equal_scene_frames(duration, count):
    total = duration * FPS
    return [(i+1)*total//count - i*total//count for i in range(count)]


def allocate_scene_frames(duration, lengths):
    """Allocate more screen time to longer spoken lines, preserving exact runtime."""
    total = duration * FPS
    minimum = min(36, total // len(lengths))
    remaining = total - minimum * len(lengths)
    weights = [max(.35, length + .15) for length in lengths]
    shares = [remaining * w / sum(weights) for w in weights]
    frames = [minimum + math.floor(share) for share in shares]
    for i in sorted(range(len(frames)), key=lambda j: shares[j] % 1, reverse=True)[:total-sum(frames)]:
        frames[i] += 1
    return frames


def music(path, duration, frames):
    """Original, upbeat synth backing track plus scene-change swishes."""
    rate, beat = 24000, 60 / 116
    samples = array("h")
    changes, elapsed = [], 0
    for count in frames[:-1]:
        elapsed += count / FPS
        changes.append(elapsed)
    state = 10997
    roots = (110, 130.8128, 146.8324, 130.8128)
    for index in range(round(rate * duration)):
        t = index / rate
        beat_index = int(t / beat)
        phase = t % beat
        eighth = t % (beat/2)
        root = roots[(beat_index//4) % 4]
        state = (1664525 * state + 1013904223) & 0xffffffff
        noise = state / 2147483648 - 1
        kick = .26 * math.sin(math.tau * (48*phase + 3*(1-math.exp(-12*phase)))) * math.exp(-15*phase)
        bass = .13 * math.sin(math.tau * root/2 * phase) * math.exp(-4*phase)
        hat = .045 * noise * math.exp(-45*eighth)
        snare = .075 * noise * math.exp(-20*phase) if beat_index % 2 else 0
        note = root * (2.0, 2.5, 3.0, 4.0)[int(t/(beat/2)) % 4]
        arp = .055 * math.sin(math.tau*note*eighth) * math.exp(-9*eighth)
        swish = 0
        for cut in changes:
            delta = t - cut
            if -.12 < delta < .23:
                envelope = max(0, 1 - abs(delta-.03)/.2)
                swish += .10 * noise * envelope + .045 * math.sin(math.tau*(500*delta+600*delta*delta))*envelope
        value = (kick+bass+hat+snare+arp+swish) * min(1, t/.12, max(0,(duration-t)/.35))
        samples.append(round(max(-.95,min(.95,value)) * 32767))
    if sys.byteorder != "little":
        samples.byteswap()
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(samples.tobytes())


def fit_narration(folder, duration, count):
    lengths = []
    for i in range(count):
        path = folder / f"voice-{i}.wav"
        length = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=noprint_wrappers=1:nokey=1", path], folder, 30).strip())
        if not math.isfinite(length) or length <= .05:
            raise ValueError("Voice segment is empty.")
        lengths.append(length)
    frames = allocate_scene_frames(duration, lengths)
    entries = []
    for i, (length, count_frames) in enumerate(zip(lengths, frames)):
        segment_duration = count_frames / FPS
        rate = max(1, length / max(.1, segment_duration-.10))
        if rate > 1.9:
            raise ValueError("Narasi terlalu panjang untuk durasi video; pilih durasi lebih panjang.")
        target = f"voice-fit-{i}.wav"
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", f"voice-{i}.wav",
             "-af", f"atempo={rate:.4f},apad,atrim=duration={segment_duration:.6f}",
             "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", target], folder, 30)
        entries.append(f"file '{target}'")
    (folder / "voice-list.txt").write_text("\n".join(entries), encoding="ascii")
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "1", "-i",
         "voice-list.txt", "-c:a", "pcm_s16le", "voice.wav"], folder, 60)
    return frames


def local_voice(folder, language, scenes, duration):
    """Try neural TTS first, then the existing Windows voice. Never use cloud TTS."""
    folder = folder.resolve()
    payload = folder / "narration.json"
    payload.write_text(json.dumps({"language": language, "lines": [s["caption"] for s in scenes]},
                                  ensure_ascii=False), encoding="utf-8-sig")
    engines = []
    if content_voice.neural_ready():
        python = os.getenv("OFFICE_VOICE_PYTHON", sys.executable)
        engines.append(("supertonic", [python, Path(content_voice.__file__).resolve(), "--folder", folder], 300))
    if sys.platform == "win32" and shutil.which("powershell.exe"):
        engines.append(("windows", ["powershell.exe", "-NoProfile", "-NonInteractive",
                       "-ExecutionPolicy", "Bypass", "-File", Path(__file__).with_name("local_voice.ps1"),
                       "-JobFolder", folder], 120))
    for name, command, timeout in engines:
        try:
            # Avoid accidentally reusing a failed engine's partial output.
            for i in range(len(scenes)):
                (folder / f"voice-{i}.wav").unlink(missing_ok=True)
            run(command, folder, timeout)
            return name, fit_narration(folder, duration, len(scenes))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            logger.warning("Narration engine %s failed (%s)", name, type(error).__name__)
    return None, equal_scene_frames(duration, len(scenes))


def render_video(project, folder, script, brief):
    folder = folder.resolve()
    project = project.resolve()
    duration = brief["duration"]
    engine, scene_frames = local_voice(folder, brief["language"], script["scenes"], duration)
    props = {"title": script["title"], "language": brief["language"], "style": brief["style"],
             "duration": duration, "scenes": script["scenes"], "scene_frames": scene_frames}
    props_file = folder / "props.json"
    props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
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
            logger.warning("Remotion unavailable; using local browser-free renderer (%s)", type(render_error).__name__)
            content_fallback.render(folder, props)
            renderer = "ffmpeg"
        music(folder / "music.wav", duration, scene_frames)
        normalize = "loudnorm=I=-16:TP=-1.5:LRA=7"
        mix = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", "silent.mp4", "-i", "music.wav"]
        if engine:
            mix.extend(["-i", "voice.wav", "-filter_complex",
                        f"[1:a]volume=0.22[m];[2:a]loudnorm=I=-16:TP=-2:LRA=7[v];[m][v]amix=inputs=2:duration=longest:normalize=0,{normalize}[a]",
                        "-map", "0:v:0", "-map", "[a]"])
        else:
            mix.extend(["-map", "0:v:0", "-map", "1:a:0", "-af", normalize])
        mix.extend(["-t", str(duration), "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-ar", "48000", "-movflags", "+faststart", "video.mp4"])
        run(mix, folder, 120)
        metadata = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                   "-of", "json", "video.mp4"], folder, 30))
        video = next(item for item in metadata["streams"] if item["codec_type"] == "video")
        if ((video["width"], video["height"]) != (720, 1280)
                or abs(float(metadata["format"]["duration"]) - duration) > 1
                or not any(item["codec_type"] == "audio" for item in metadata["streams"])):
            raise ValueError("Video tidak lolos QA resolusi, durasi atau audio.")
        run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", "video.mp4", "-f", "null", "-"], folder, 120)
        return {"audio_mode": "local_voice" if engine else "music_only", "voice_engine": engine,
                "renderer": renderer}
    except (OSError, KeyError, StopIteration, subprocess.SubprocessError) as error:
        if isinstance(error, subprocess.CalledProcessError):
            logger.warning("Video render subprocess failed: %s", (error.stderr or "")[-1500:])
        raise ValueError("Render gagal. Cek Node, Remotion, Chrome, dan FFmpeg pada worker.") from error
