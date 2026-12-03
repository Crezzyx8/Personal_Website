import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

import content_studio as studio

SCRIPT = {
    "title": "AI Career Starter Kit",
    "hooks": ["Siap apply kerja?", "Periksa CV dulu", "Jangan asal kirim CV",
              "Buat CV yang relevan", "Mulai dari pengalaman nyata"],
    "scenes": [{"headline": title, "caption": caption, "visual": visual, "points": [point]}
               for title, caption, visual, point in [
                   ("CV siap?", "Cek CV sebelum apply.", "hook", "Fresh graduate"),
                   ("Cek relevansi", "Baca deskripsi lowongan.", "checklist", "Pengalaman nyata"),
                   ("Interview", "Coba latihan dengan AI.", "message", "Pertanyaan interview"),
                   ("Career kit", "Kit sedang disiapkan.", "product", "CV dan tracker"),
                   ("Mau update?", "Ketik KIT jika tertarik.", "cta", "Komentar KIT"),
               ]],
}
SCRIPT_TEXT = {
    **SCRIPT,
    "scenes": [{key: value for key, value in scene.items() if key != "visual"} for scene in SCRIPT["scenes"]],
}
MARKETING = {
    "threads": ["Cek CV sebelum apply.", "Career Kit sedang disiapkan.", "Reply KIT untuk update."],
    "tiktok_caption": "Cek CV sebelum apply #FreshGraduate",
    "youtube_title": "3 tips CV",
    "youtube_description": "Siapkan CV yang relevan.",
    "sales_reply": "Makasih, produk belum tersedia.",
}


class ContentStudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.jobs = Path(self.tmp.name)
        self.patch = patch.object(studio, "JOBS", self.jobs)
        self.patch.start()
        self.app = FastAPI()
        self.app.include_router(studio.router)
        self.client = TestClient(self.app)

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_launch_requires_valid_link(self):
        with self.assertRaises(ValidationError):
            studio.ContentRequest(topic="CV tips", audience="Graduates", campaign="live", product="Kit")
        with self.assertRaises(ValidationError):
            studio.ContentRequest(topic="CV tips", audience="Graduates", campaign="live",
                                  product="Kit", checkout_url="http://shop.example")
        brief = studio.ContentRequest(topic="CV tips", audience="Graduates", checkout_url="https://shop.example")
        self.assertEqual(brief.checkout_url, "")

    def test_hook_score_english_and_indonesian(self):
        self.assertTrue(all(row["score"] is None for row in studio.rank_hooks(SCRIPT["hooks"], "id")))
        ranked = studio.rank_hooks(["What you need before your first interview", "Welcome to my video"], "en")
        self.assertTrue(all(isinstance(row["score"], int) for row in ranked))
        self.assertGreaterEqual(ranked[0]["score"], ranked[1]["score"])

    def test_marketing_job_api_and_bundle(self):
        with patch.object(studio, "ollama_ready", return_value=True), patch.object(studio, "chat", return_value=MARKETING):
            response = self.client.post("/content/jobs", json={"topic": "CV tips", "audience": "Students", "deliverable": "marketing"})
            self.assertEqual(response.status_code, 202)
            job_id = response.json()["id"]
            self.wait_for_job(job_id)
            job = studio.read_job(job_id)
            self.assertEqual(job["status"], "completed")
            self.assertFalse(job["video_ready"])
            self.assertEqual(job["marketing"], MARKETING)
            self.assertEqual(self.client.get(f"/content/jobs/{job_id}/bundle").status_code, 200)
            self.assertEqual(self.client.get(f"/content/jobs/{job_id}/video").status_code, 404)
            self.assertEqual(self.client.get("/content/jobs/invalid/video").status_code, 404)

    def test_video_job_pipeline(self):
        def fake_render(project, folder, script, brief):
            (folder / "video.mp4").write_bytes(b"test-video")
            return {"audio_mode": "music_only", "renderer": "ffmpeg"}
        with patch.object(studio, "ollama_ready", return_value=True), patch.object(studio, "ready_to_render", return_value=True), patch.object(studio, "chat", side_effect=[SCRIPT_TEXT, MARKETING]), patch.object(studio, "render_video", side_effect=fake_render):
            response = self.client.post("/content/jobs", json={"topic": "CV tips", "audience": "Students", "deliverable": "video"})
            self.assertEqual(response.status_code, 202)
            job_id = response.json()["id"]
            self.wait_for_job(job_id)
            job = studio.read_job(job_id)
            self.assertEqual(job["status"], "completed")
            self.assertEqual(job["audio_mode"], "music_only")
            self.assertEqual(job["script"], SCRIPT)
            self.assertEqual(self.client.get(f"/content/jobs/{job_id}/video").content, b"test-video")

    def test_ollama_request_uses_pydantic_schema(self):
        reply = {"message": {"content": json.dumps(SCRIPT_TEXT)}, "done_reason": "stop"}
        with patch.object(studio, "urlopen", return_value=io.BytesIO(json.dumps(reply).encode())) as http:
            result = studio.ask(studio.ScriptDraft, studio.SCRIPT_PROMPT, {"topic": "CV"}, 2000)
        payload = json.loads(http.call_args.args[0].data)
        schema = payload["format"]
        self.assertEqual(schema, studio.ScriptText.model_json_schema())
        self.assertEqual(schema["properties"]["scenes"]["minItems"], 5)
        self.assertNotIn("visual", schema["$defs"]["SceneText"]["properties"])
        self.assertFalse(payload["think"])
        self.assertEqual(payload["options"]["temperature"], 0)
        self.assertEqual(result.model_dump(), SCRIPT)

    def test_retry_corrects_invalid_hook_count(self):
        invalid = {**SCRIPT_TEXT, "hooks": ["only one"]}
        with patch.object(studio, "chat", side_effect=[invalid, SCRIPT_TEXT]) as chat:
            result = studio.ask(studio.ScriptDraft, studio.SCRIPT_PROMPT, {}, 2000)
        self.assertEqual(result.model_dump(), SCRIPT)
        self.assertEqual(chat.call_count, 2)
        self.assertIn("hooks: too_short", chat.call_args.args[0])
        self.assertGreater(chat.call_args.kwargs["max_tokens"], 2000)

    def test_retry_handles_incomplete_json(self):
        broken_reply = {"message": {"content": '{"threads": ['}, "done_reason": "length"}
        good_reply = {"message": {"content": json.dumps(MARKETING)}, "done_reason": "stop"}
        responses = [io.BytesIO(json.dumps(reply).encode()) for reply in (broken_reply, good_reply)]
        with patch.object(studio, "urlopen", side_effect=responses) as http:
            result = studio.ask(studio.MarketingDraft, studio.MARKETING_PROMPT, {}, 1800)
        self.assertEqual(result.model_dump(), MARKETING)
        self.assertEqual(json.loads(http.call_args.args[0].data)["format"], studio.MarketingDraft.model_json_schema())
        self.assertIn("token limit reached", json.loads(http.call_args.args[0].data)["messages"][0]["content"])

    def test_recover_interrupted(self):
        job = {"id": "a" * 32, "created": "2026-12-01", "status": "render"}
        (self.jobs / job["id"]).mkdir()
        studio.change(job, "render", "Rendering")
        studio.recover_content()
        self.assertEqual(studio.read_job(job["id"])["status"], "failed")

    def wait_for_job(self, job_id):
        import time
        for _ in range(100):
            job = studio.read_job(job_id)
            if job["status"] not in studio.ACTIVE and not studio.LOCK.locked():
                return
            time.sleep(.02)
        self.fail("Job did not finish")


if __name__ == "__main__":
    unittest.main()
