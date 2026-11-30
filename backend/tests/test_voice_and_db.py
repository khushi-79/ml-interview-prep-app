"""
Unit tests for DatabaseService (SQLite persistence) and Voice endpoints.
"""

import sys
import unittest
import tempfile
import shutil
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from services.db_service import DatabaseService
from services.voice_service import voice_service
from app import app


class TestDatabaseService(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.db = DatabaseService(db_path=Path(self.test_dir) / "test.db")

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_session_lifecycle(self):
        sess = self.db.upsert_session("test_sess_001", {"user": "alice"})
        self.assertIsNotNone(sess)
        self.assertEqual(sess["session_id"], "test_sess_001")

        fetched = self.db.get_session("test_sess_001")
        self.assertEqual(fetched["session_id"], "test_sess_001")
        self.assertEqual(fetched["metadata"]["user"], "alice")

    def test_messages_persistence(self):
        self.db.add_message("test_sess_002", "user", "Hello Coach")
        self.db.add_message("test_sess_002", "assistant", "Hello! How can I help?")

        history = self.db.get_history("test_sess_002")
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["role"], "user")
        self.assertEqual(history[0]["content"], "Hello Coach")
        self.assertEqual(history[1]["role"], "assistant")
        self.assertEqual(history[1]["content"], "Hello! How can I help?")

        self.db.clear_history("test_sess_002")
        cleared = self.db.get_history("test_sess_002")
        self.assertEqual(len(cleared), 0)

    def test_voice_transcription_storage(self):
        row_id = self.db.save_voice_transcription(
            session_id="test_sess_003",
            transcription_text="What is RMSNorm?",
            audio_format="audio/webm"
        )
        self.assertGreater(row_id, 0)

    def test_thread_management(self):
        t1 = self.db.create_thread("sess_thread_test", "Topic 1: Transformers")
        self.assertEqual(t1["title"], "Topic 1: Transformers")
        self.assertTrue(t1["thread_id"].startswith("th_"))

        self.db.add_message("sess_thread_test", "user", "Explain self attention", thread_id=t1["thread_id"])
        self.db.add_message("sess_thread_test", "assistant", "Self attention maps queries...", thread_id=t1["thread_id"])

        threads = self.db.get_threads("sess_thread_test")
        self.assertEqual(len(threads), 1)
        self.assertEqual(threads[0]["message_count"], 2)

        history = self.db.get_history("sess_thread_test", thread_id=t1["thread_id"])
        self.assertEqual(len(history), 2)

        self.db.delete_thread("sess_thread_test", t1["thread_id"])
        remaining = self.db.get_threads("sess_thread_test")
        self.assertEqual(len(remaining), 0)


class TestVoiceEndpoints(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_transcribe_empty_error(self):
        res = self.client.post("/api/transcribe", json={})
        self.assertEqual(res.status_code, 400)

    def test_transcribe_with_payload(self):
        import base64
        fake_audio = base64.b64encode(b"RIFF....WAVEfmt ....data....test").decode("utf-8")
        res = self.client.post(
            "/api/transcribe",
            json={"audio_base64": fake_audio, "mime_type": "audio/webm", "session_id": "test_audio_session"}
        )
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data.get("success"))
        self.assertIn("text", data)

    def test_tts_endpoint(self):
        res = self.client.post(
            "/api/tts",
            json={"text": "Adam optimizer combines momentum with adaptive learning rates.", "session_id": "test_tts"}
        )
        # Should return 200 with audio/mpeg or audio/wav
        self.assertIn(res.status_code, [200, 503])
        if res.status_code == 200:
            self.assertTrue(len(res.data) > 0)


if __name__ == "__main__":
    unittest.main()
