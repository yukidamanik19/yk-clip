"""Run synthetic checks or compare clips against hand-labelled timestamps.
Usage: python scripts/benchmark_studio.py [results.json labels.json]
results.json is a list of clips or a project with clips; labels.json is an
array of timestamps in seconds. A hit means that a clip includes a label.
"""
import sys
import json
from pathlib import Path
import asyncio
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.services import studio

def measure(clips,labels):
    def covers(c,t):
        return c['start_time']<=t<=c['end_time']
    top=clips[:10]
    return dict(labels=len(labels),clips=len(clips),
                recall=sum(any(covers(c,t) for c in clips) for t in labels)/max(1,len(labels)),
                precision_top10=sum(any(covers(c,t) for t in labels) for c in top)/max(1,len(top)),
                duplicates=sum(any(studio.duplicate(c,k) for k in clips[:i]) for i,c in enumerate(clips)))

if __name__=='__main__':
    if len(sys.argv)==3:
        data,labels=[json.loads(Path(p).read_text()) for p in sys.argv[1:]]
        print(measure(data['clips'] if isinstance(data,dict) else data,labels))
    else:
        original=[dict(start_time=a,end_time=b,virality_score=80) for a,b in [(0,12),(1,12),(65,78)]]
        events=studio.events([[11,.25,.8,'tl'],[38,.9,.7,'tl']], [dict(start=0,end=10),dict(start=15,end=24)],[],'windah')
        labels=[14,38,72]
        print('Synthetic input',measure(original,labels))
        result=asyncio.run(studio.rank(original,events,[],(0,90,8,20),'windah',None,0,'','','',{}))
        print('Synthetic result',measure(result,labels))
