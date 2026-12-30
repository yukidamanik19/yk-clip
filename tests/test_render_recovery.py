import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from backend.render_worker import render_progress
from backend.video.face_track import MAX_KEYFRAMES, _normalize_keyframes
from backend.video_engine import _run_ffmpeg_command_with_progress


class RenderRecoveryTests(unittest.TestCase):
    def test_paired_holds_over_limit_keep_endpoints(self):
        keys = [(i / 4, .2 if i % 4 < 2 else .8) for i in range(MAX_KEYFRAMES + 1)]
        result = _normalize_keyframes(keys)
        self.assertEqual(len(result), MAX_KEYFRAMES)
        self.assertEqual((result[0], result[-1]), (keys[0], keys[-1]))
        self.assertTrue(all(a[0] < b[0] for a, b in zip(result, result[1:])))

    def test_silent_encoder_times_out(self):
        start = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            _run_ffmpeg_command_with_progress(
                [sys.executable, "-c", "import time; time.sleep(10)", "-progress"], 1, .2)
        self.assertLess(time.monotonic() - start, 4)

    def test_tracking_then_static_then_encoding(self):
        status = {}
        with patch("backend.render_worker.time.monotonic", return_value=10) as clock:
            stage, progress = render_progress(status, 52.8)
            stage("tracking")
            self.assertEqual(status["step_progress"], 0)
            stage("static")
            stage("h264_videotoolbox")
            clock.return_value = 13
            progress(.25)
            self.assertEqual(status["step_progress"], 25)
            self.assertEqual(status["eta_sec"], 9)
            self.assertIn("crop statis", status["step_detail"])
            progress(1)
            self.assertEqual(status["current_step"], 4)
            self.assertLess(status["progress_percent"], 100)
