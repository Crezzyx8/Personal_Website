"""Local neural narration. No network or model download during content generation."""
import argparse
import json
import os
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent / "models" / "supertonic3"
MODEL_REPO = "supertone-oss-archive/supertonic-3"
MODEL_REVISION = "aafc6e32416a594460b32413efc49d7fe4ce6d46"
READY_FILE = "office-voice-ready"
VOICE = "M1"


def neural_ready():
    return (MODEL_DIR / READY_FILE).is_file()


def make_engine():
    from supertonic import TTS
    # A local, explicitly downloaded model. Never call a cloud inference endpoint.
    os.environ.setdefault("SUPERTONIC_INTRA_OP_THREADS", "2")
    os.environ.setdefault("SUPERTONIC_INTER_OP_THREADS", "1")
    return TTS(model="supertonic-3", model_dir=MODEL_DIR, auto_download=False)


def synthesize(folder):
    data = json.loads((folder / "narration.json").read_text(encoding="utf-8-sig"))
    if data["language"] not in {"en", "id"}:
        raise ValueError("Unsupported narration language.")
    tts = make_engine()
    style = tts.get_voice_style(voice_name=VOICE)
    for index, line in enumerate(data["lines"]):
        wav, _ = tts.synthesize(str(line), voice_style=style, lang=data["language"],
                                total_steps=8, speed=1.12)
        tts.save_audio(wav, str(folder / f"voice-{index}.wav"))


def setup():
    from huggingface_hub import snapshot_download
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    # Pin the archived upstream model and retain its accompanying license.
    snapshot_download(repo_id=MODEL_REPO, revision=MODEL_REVISION, local_dir=MODEL_DIR,
                      allow_patterns=["onnx/*", "voice_styles/*", "LICENSE", "README.md"])
    tts = make_engine()
    style = tts.get_voice_style(voice_name=VOICE)
    wav, _ = tts.synthesize("Halo, ini tes narasi Bahasa Indonesia.", voice_style=style,
                            lang="id", total_steps=8, speed=1.12)
    tts.save_audio(wav, str(MODEL_DIR / "voice-test.wav"))
    (MODEL_DIR / READY_FILE).write_text(MODEL_REVISION, encoding="ascii")
    print("Voice ready. Test audio:", MODEL_DIR / "voice-test.wav")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--setup", action="store_true")
    parser.add_argument("--folder", type=Path)
    args = parser.parse_args()
    if args.setup:
        setup()
    elif args.folder and neural_ready():
        synthesize(args.folder)
    else:
        parser.error("Run --setup once before generating voice.")
