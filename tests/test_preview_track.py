import unittest
from unittest.mock import patch

from backend.video.preview_track import timeline


@patch("backend.video_engine.get_video_file_metadata", return_value={"width": 1920, "height": 1080})
@patch("backend.video.track_worker.track")
class PreviewTrackTests(unittest.TestCase):
    @patch.dict("os.environ", {"CHEATCLIP_AUDIO_SNAP": "1"})
    @patch("backend.video.audio_snap.find_pause_trims", return_value=(.25, .1))
    def test_trim_matches_export(self, trims, track, meta):
        track.return_value = (None, {"face_coverage": 1, "keyframes": [(0, .2), (.1, .4), (1, .7)]})
        result = timeline("clip.mp4", "auto", False)
        self.assertEqual(result["offset"], .25)
        self.assertEqual(result["keys"], [(0, .4), (.75, .7)])
        original = timeline("clip.mp4", "auto", True)
        self.assertEqual(original["keys"], track.return_value[1]["keyframes"])
        trims.assert_called_once()

    def test_low_coverage_keeps_static_focus(self, track, meta):
        track.return_value = ({"cx": .7}, {"face_coverage": .15, "keyframes": [(0, .2), (1, .8)]})
        result = timeline("clip.mp4", "auto", True)
        self.assertEqual(result["box"]["cx"], .7)
        self.assertEqual(result["keys"], [])
