import unittest
from unittest.mock import patch
from backend.video.comedy import bounds, plan, BUZZ
from backend.routers.comedy import Options, Row
from pydantic import ValidationError


class ComedyTests(unittest.TestCase):
    def test_windows(self):
        for duration in (.5, 7, 13, 55):
            for punch in (0, duration / 2, duration - .1):
                a,b = bounds(duration,punch,10,15,20,[])
                self.assertTrue(0 <= a <= punch < b <= duration)
                self.assertTrue(min(duration,10) <= b-a <= 20)

    def test_hold_and_word_boundary(self):
        words = [dict(start=27,end=27.7,word="tante")]
        a,b = bounds(45,26,10,15,20,words)
        self.assertEqual(b,27.7)
        self.assertGreater(b,bounds(45,26,10,15,20,words,hold=False)[1])

    def test_offline(self):
        data = [dict(title="Momen",duration=32,asset=str(i),origin=0,words=[],
                     peaks=[dict(t=21,score=i*.9)]) for i in range(2)]
        settings = Options(ai=False).model_dump()
        result = plan(data,settings,"")
        self.assertFalse(result["ai"])
        self.assertEqual(result["rows"][0]["asset"],"1")
        with patch("backend.video.comedy.direction",side_effect=TimeoutError):
            rows=plan(data,dict(settings,ai=True,reorder=False,trim=False,captions=False),"test")["rows"]
        self.assertEqual([r["asset"] for r in rows],["0","1"])
        self.assertEqual((rows[0]["start"],rows[0]["end"],rows[0]["caption"]),(0,32,""))

    def test_assets(self):
        self.assertEqual(BUZZ.read_bytes()[:4],b"RIFF")
        with self.assertRaises(ValidationError):
            Row(asset="../source",title="Momen",start=0,end=1)

class ShortCaptionTests(unittest.TestCase):
    def test_caption_constraints(self):
        from backend.video.comedy import short_caption
        opts = Options().model_dump()
        for i, text in enumerate(["Lah kok kabur lagi 😅🤣🤣", "😹", "Otak loading 😸", "", "Gas 🔥", "🤨 waduh 😭 bang"]):
            output = short_caption(text, "Tante masuk rumah", opts, i)
            self.assertRegex(output, r"^(?:[\w'-]+ ){2,3}[😭🤣😹😸]$")
        self.assertEqual(short_caption("Otak loading 😹", "", opts), "Otak loading 😹")
        self.assertEqual(short_caption("Otak loading 😹", "", dict(opts,emoji=False)), "Otak loading")

    def test_fixed_order_and_regeneration(self):
        from backend.video.comedy import polish
        from unittest.mock import Mock
        opts = Options(reorder=False).model_dump()
        records = [dict(title="Tante balik",duration=20,asset=str(i),origin=i,words=[],peaks=[]) for i in [12,65,129]]
        items = [dict(id=i, caption="kok malah balik lagi 🔥") for i in [2,1,0]]
        with patch("backend.video.comedy.direction", return_value={"items":items}):
            rows = plan(records,opts,"test")["rows"]
        reply=Mock()
        import json
        reply.json.return_value={"choices":[{"message":{"content":json.dumps({"items":items})}}]}
        with patch("backend.video.comedy.metadata", return_value={"words":[]}), patch("httpx.post", return_value=reply):
            self.assertTrue(polish(rows,opts,"test"))
        self.assertEqual([r["origin"] for r in rows],[12,65,129])
        for row in rows:
            self.assertRegex(row["caption"],r"^kok malah balik [😭🤣😹😸]$")

class IntroVoiceTests(unittest.TestCase):
    def test_cached_title_works_without_key(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import Mock
        from backend.video.comedy_voice import deadpan
        with tempfile.TemporaryDirectory() as root, patch("backend.video.comedy_voice.CACHE", Path(root)), \
             patch.dict("os.environ", CLIP_JOB_DIR=root), patch("httpx.post") as post, \
             patch("backend.video.comedy_voice.subprocess.run",return_value=Mock(returncode=0)):
            (Path(root)/"deadpan.wav").write_bytes(b"a"*16000)
            a=deadpan("Windah Main Gunung Sumbing","test")
            self.assertEqual(a,deadpan(" Windah Main   Gunung Sumbing ",""))
            self.assertEqual(post.call_count,1)
            self.assertEqual(post.call_args.kwargs["json"]["voice"],"echo")
            self.assertEqual(post.call_args.kwargs["json"]["speed"],1.15)
            with self.assertRaises(ValueError):
                deadpan("Judul lain","")

class MemeVoiceTests(unittest.TestCase):
    def test_only_exact_title_reuses_the_reference(self):
        from pathlib import Path
        from backend.video.comedy_voice import meme_intro
        import tempfile
        with tempfile.TemporaryDirectory() as folder, patch("backend.video.comedy_voice.CACHE",Path(folder)), \
             patch("backend.video.comedy_voice.REFERENCE",Path(folder)/"ref.wav"), \
             patch("backend.video.comedy_voice.deadpan",side_effect=ValueError("TTS")) as synth:
            with self.assertRaisesRegex(ValueError,"referensi"):
                meme_intro("Windah Mount Sumbing","")
            ref=Path(folder)/"ref.wav"
            ref.touch()
            self.assertEqual(meme_intro("  windah MOUNT  Sumbing ",""),ref)
            synth.assert_not_called()
            with self.assertRaisesRegex(ValueError,"TTS"):
                meme_intro("Windah Mount Sumbing 2","")
            synth.assert_called_once()

    def test_shaped_voice_padding(self):
        import tempfile
        from pathlib import Path
        import numpy as np
        try:
            import parselmouth as pm
        except ImportError:
            self.skipTest("Local Mac voice dependency")
        from backend.video.comedy_voice import shape_meme
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"source.wav"
            out=Path(folder)/"output.wav"
            pm.Sound(.2*np.sin(2*np.pi*130*np.arange(48000)/48000),48000).save(str(path),"WAV")
            shape_meme(path,out)
            result=pm.Sound(str(out))
            self.assertAlmostEqual(result.duration,.19+1.15/1.58+.65,delta=.03)
            self.assertFalse(result.values[0,:9000].any())
            self.assertFalse(result.values[0,-31000:].any())
            self.assertGreater(np.max(result.values),.01)
