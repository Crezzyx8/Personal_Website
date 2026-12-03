import math
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import content_fallback
import content_render


class ContentRenderTests(unittest.TestCase):
    def test_scene_lengths_preserve_duration(self):
        for duration in (15, 30, 45):
            lengths = content_render.allocate_scene_frames(duration, [1.0, 2.0, 3.5, 2.3, 5.0])
            self.assertEqual(sum(lengths), duration * 24)
            self.assertTrue(all(frames >= 36 for frames in lengths))
            self.assertGreater(lengths[4], lengths[0])

    def test_animation_changes_frames(self):
        props = {"style": "dark", "duration": 15, "scenes": [
            {"headline": f"Scene {i}", "caption": "Short line", "points": ["Point"], "visual": key}
            for i, key in enumerate(("hook", "checklist", "message", "product", "cta"))
        ]}
        lengths = [72]*5
        for i in range(5):
            start = 72*i
            first = content_fallback.frame_image(props, start+12, lengths)
            second = content_fallback.frame_image(props, start+32, lengths)
            self.assertEqual(first.size, (720,1280))
            self.assertNotEqual(first.tobytes(), second.tobytes())

    def test_music_has_audible_nonzero_signal(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "music.wav"
            content_render.music(path, 2, [24,24])
            with wave.open(str(path), "rb") as stream:
                raw = stream.readframes(stream.getnframes())
                self.assertEqual(stream.getnframes(), 48000)
                from array import array
                data = array("h", raw)
                rms = math.sqrt(sum(x*x for x in data)/len(data))
                self.assertGreater(rms, 500)

    def test_voice_missing_remains_explicit_music_only(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(content_render.content_voice, "neural_ready", return_value=False), patch.object(content_render.sys, "platform", "linux"):
                engine, frames = content_render.local_voice(Path(temp), "id", [{"caption":"Halo"}]*5, 15)
            self.assertIsNone(engine)
            self.assertEqual(frames, [72]*5)


if __name__ == "__main__":
    unittest.main()
