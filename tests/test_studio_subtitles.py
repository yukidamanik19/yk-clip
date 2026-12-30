import unittest
from unittest.mock import patch, AsyncMock
from backend.services.studio_subtitles import normalize_words, reviewed_words, correct
from backend.services.render_cache import render_cache_key
from backend.services.render_service import _subtitle_words
from backend.schemas.render import RenderSettingsModel


class StudioSubtitles(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.clip = dict(start_time=5, end_time=10, title="Windah")
        self.words = [dict(start=.5, end=.8, word="Ges!")]

    def test_timing_and_vocabulary(self):
        source = [dict(start=.2, end=3, word="windah!"), dict(start=.5, end=1, word="lu")]
        words = normalize_words(source, 5, "Windah, NPC")
        self.assertEqual(words[0], dict(start=.2, end=.5, word="Windah!"))
        self.assertEqual(words[1]["word"], "lu")

    def test_invalid_editor_input(self):
        for w in [dict(start=0,end=10,word="x"),dict(start=0,end=1,word="{x}"),dict(start=1,end=.7,word="a")]:
            with self.assertRaises(ValueError):
                reviewed_words(dict(self.clip,subtitle_words=[w]))

    def test_cache_includes_text_and_timing(self):
        def key(words):
            return render_cache_key("video",dict(self.clip,subtitle_words=words),{},[],1)
        self.assertNotEqual(key(self.words), key([dict(self.words[0],word="Bang")]))
        self.assertNotEqual(key(self.words), key([dict(self.words[0],start=.3)]))

    async def test_empty_edits_keep_silence(self):
        result = await _subtitle_words(dict(self.clip,subtitle_words=[]), RenderSettingsModel(), "", [], "", None, "id", {})
        self.assertEqual(result, [])

    async def test_caption_selection_and_editor_priority(self):
        settings = RenderSettingsModel(subtitle_source="captions")
        lines = [dict(start=5,end=6,text="Ges!",words=[dict(start=5.5,end=5.8,word="Ges!")])]
        result = await _subtitle_words(self.clip,settings,"",lines,"",None,"id",{})
        self.assertEqual(result, self.words)
        changed = dict(self.clip,subtitle_words=[dict(self.words[0],word="Bjir!")])
        result = await _subtitle_words(changed,settings,"",lines,"",None,"id",{})
        self.assertEqual(result[0]["word"],"Bjir!")

    async def test_correction_does_not_merge_or_add_words(self):
        from httpx import Response,Request
        data = {"choices":[{"message":{"content":'{"edits":[{"i":0,"original":"Winda","word":"Windah"},{"i":1,"original":"ges","word":"ada dua"},{"i":1,"original":"abc","word":"nah"},{"i":2,"word":"lagi"}]}'}}]}
        with patch("httpx.AsyncClient.post",new=AsyncMock(return_value=Response(200,request=Request("POST","https://example.test"),json=data))):
            self.assertEqual(await correct(["Winda","ges"],"Windah","test"),["Windah","ges"])

    def test_ass_does_not_fill_silent_reactions(self):
        import tempfile
        from pathlib import Path
        from backend.video_engine import generate_ass_file
        clip = dict(self.clip,subtitle_words=self.words+[dict(word="Bjir!",start=3.5,end=4.)])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'test.ass'
            generate_ass_file(reviewed_words(clip), "viral_pop", "Outfit", str(path), duration_seconds=5)
            events = [s for s in path.read_text().splitlines() if s.startswith('Dialogue:')]
            self.assertEqual(len(events),2)
            self.assertIn('0:00:00.50,0:00:00.80',events[0])
            self.assertIn('0:00:03.50,0:00:04.00',events[1])
            self.assertIn("BJIR!", events[1])

    def test_phrase_glossary_without_changing_timing(self):
        words = [dict(start=0,end=.2,word="Go"),dict(start=.2,end=.4,word="let!")]
        result = normalize_words(words,5,"Windah, go let=gua liat")
        self.assertEqual([w["word"] for w in result], ["gua","liat!"])
        self.assertEqual(result[1]["start"],.2)
        self.assertEqual(normalize_words([dict(word="!",start=0,end=.1)],5), [])

    async def test_no_translation(self):
        from httpx import Response,Request
        data = {"choices":[{"message":{"content":'{"edits":[{"i":0,"original":"red","word":"merah"}]}'}}]}
        with patch("httpx.AsyncClient.post",new=AsyncMock(return_value=Response(200,request=Request("POST","https://example.test"),json=data))):
            self.assertEqual(await correct(["red","thread"],"","test"),["red","thread"])

    def test_auto_correction_protects_names_prefixes_and_manual_edits(self):
        from backend.services.studio_subtitles import apply_edits, protected_indices
        words = ["Jen,", "melihat", "Winda", "ges", "itu", "itu", "oke"]
        locked = protected_indices(words, [6], True, True)
        self.assertEqual(locked, {3,4,5,6})
        candidates = ["Jeng,", "lihat", "Windah", "gas", "ini", "ini", "okay"]
        edits = [{"i":i, "original":w, "word":candidates[i]} for i,w in enumerate(words)]
        results = apply_edits(words, "Windah", {"edits":edits}, locked, True)
        self.assertEqual(results, ["Jen,", "melihat", "Windah", "ges", "itu", "itu", "oke"])
        self.assertEqual(protected_indices(words, [], False, False), set())
