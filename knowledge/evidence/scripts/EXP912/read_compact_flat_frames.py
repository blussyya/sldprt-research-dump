"""EXP-912. Read the abbreviated zero-translation flat placement pairs."""
from pathlib import Path
from collections import Counter, defaultdict
import json
import struct
import sys

P=Path(__file__).resolve().parents[1]
for n in (183,192,195,859,911):
    sys.path.insert(0,str(P/f'EXP{n}'))
from parameters import candidates,features_tag,inputs
from read_flat_box_rectangles import read as checked_old
from read_owned_flat_rectangles import read as checked_new

OFFSETS={14000:1882,16000:1872}
SHORT=bytes(24)+struct.pack('<d',1)


def pair(b,a,d,end):
    w=a+d
    return a>0 and w+32<=end and b[a-1]==b[w-1]==0 and b[a:a+32]==b[w:w+32]==SHORT


def read(root,maps):
    count=Counter()
    modern=defaultdict(list)
    for r in checked_new(root,maps):
        if r['save']==16000:
            modern[r['file']].append(r)
    rows=[]
    for f in inputs(root,maps):
        if f['version']==14000:
            sets=[dict(stream=s['id'],resolved=[
                   dict(body=q['a'],frameAt=q['frame']) for q in checked_old(f,s,Counter())])
                  for s in f['streams'] if s['type']=='Config-N-ResolvedFeatures']
        else:
            sets=modern.pop(f['sha'],[])
        for r in sets:
            s=f['streams'][r['stream']]
            b=s['data']
            nodes=[q[0]for q in candidates(b,features_tag(b))]
            for v in r['resolved']:
                h=v['body']
                end=next((q for q in nodes if q>h),len(b))
                a=h+OFFSETS[f['version']]
                if v['frameAt']:
                    count['explicitPair']+=1
                    assert not pair(b,a,101,end)
                    continue
                assert pair(b,a,101,end)
                assert not pair(b,a-2,101,end) and not pair(b,a+2,101,end)
                assert not pair(b,a,173,end) and not pair(b,a,99,end) and not pair(b,a,103,end)
                w=a+101
                for p in (a,w):
                    assert len(b[p:p+32])==32
                rows.append(dict(file=f['sha'],version=f['version'],stream=s['id'],box=h,
                                 owningAtom=v.get('atom'),payloadAt=[a,w],flagsAt=[a-1,w-1],
                                 rotationStored=False,translationIsExactPositiveZero=True,scale=1))
                count['compactPair']+=1
    assert not modern
    return dict(count=count,rows=sorted(rows,key=lambda q:(q['file'],q['stream'],q['box'])))


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:])),indent=2))
