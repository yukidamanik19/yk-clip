import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock
from backend.services import studio as s, studio_store as db
from backend.schemas.analyze import AnalyzeRequest
from backend.services.render_cache import render_cache_key


def clip(a=0,b=12,score=70):
    return dict(start_time=a,end_time=b,virality_score=score,key_quotes=[],title="Test")


def rank(clips,events=None,profile="windah",budget=0):
    stats={}
    result=asyncio.run(s.rank(clips,events or [],[],(0,60,8,20),profile,"file",budget,"dummy","model","",stats))
    return result,stats


class StudioTests(unittest.TestCase):
    def test_silent_reaction(self):
        lines=[dict(start=0,end=10),dict(start=15,end=20)]
        events=s.events([[11,0,.7,"tl"]],lines,[],"windah")
        result,_=rank([clip()],events)
        self.assertTrue(result[0]["preserve_pause"])
        self.assertGreaterEqual(result[0]["end_time"],15)

    def test_no_face_no_silent_reaction(self):
        events=s.events([[10,.7,0,""]],[],[1]*20+[0]*5,"windah")
        self.assertFalse(events[0]["silent"])

    def test_outside_transcript(self):
        events=s.events([[35,.85,.8,"tl"]],[],[],"windah")
        results,_=rank([clip()],events)
        self.assertTrue(any(x["start_time"]<=35<=x["end_time"] for x in results))
        self.assertEqual(len(rank([clip()],events,"education")[0]),1)

    def test_quality_and_duplicates(self):
        weak=clip(0,12,95)
        weak["quality_flags"]=["not_standalone","intro_greeting"]
        results,stats=rank([weak,clip(1,13,88),clip(25,45,90)])
        self.assertEqual(stats["duplicates"],1)
        self.assertEqual([c["start_time"] for c in results],[25,1])

    def test_repeated_quotes(self):
        a,b=clip(),clip(22,34)
        a["key_quotes"]=b["key_quotes"]=["one two three four five six seven"]
        self.assertTrue(s.duplicate(a,b))

    def test_separate_render_cache(self):
        c=clip()
        a=render_cache_key("fixture",c,{},[],1)
        c["preserve_pause"]=True
        self.assertNotEqual(a,render_cache_key("fixture",c,{},[],1))

    def test_database_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(db,"ROOT",Path(folder)):
            db.save("faces","key",[1,2,3])
            self.assertEqual(db.read("faces","key"),[1,2,3])
            self.assertIsNone(db.read("vision","key"))

    def test_vision_limit_and_fallback(self):
        with patch.object(s,"vision",AsyncMock(side_effect=TimeoutError)) as review:
            results,stats=rank([clip(),clip(25,40)],budget=1)
            self.assertEqual(len(results),2)
            self.assertEqual(stats["failed"],1)
            self.assertEqual(review.await_count,1)
            self.assertEqual(AnalyzeRequest(url="test").vision_limit,0)

    def test_range(self):
        results,_=rank([clip(-4,10),clip(57,67),clip(66,75)])
        self.assertTrue(all(0<=c["start_time"]<c["end_time"]<=60 for c in results))
