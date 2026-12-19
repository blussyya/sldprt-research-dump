"""Compare independently read depth predictions against named native cap pairs."""
from collections import defaultdict
import json
from pathlib import Path
import sys

T=1e-9


def main(prediction,*witnesses):
    rows=json.loads(prediction.read_text())
    keys={ (r['file'],r['stream'],r['owner']) for r in rows }
    source=defaultdict(list)
    for p in witnesses:
        for r in json.loads(p.read_text()):
            k=r['file'],r['stream'],r['owner']
            if k not in keys:
                continue
            for q in r['checks']:
                if q['height'] is not None:
                    source[k].append([r['selector'],q['stage'],q['body'],q['height']])
    for r in rows:
        h,i,owner=(r[k] for k in ('file','stream','owner'))
        near,far=r['nearLevel'],r['farLevel']
        sign=(-1)**r['reverse']
        mag=r['depthMetres']
        cap=defaultdict(lambda:defaultdict(set))
        for sel,stage,body,height in source.pop((h,i,owner)):
            cap[tuple(stage),body][sel].add(height)
        compare=[]
        for (stage,body),D in cap.items():
            if set(D)!={0,1}or any(len(x)!=1 for x in D.values()):
                continue
            v0,=D[0]
            v1,=D[1]
            error=max(abs(v0-near),abs(v1-far))
            opposite=max(abs(v0+near),abs(v1+far))
            no_offset=max(abs(v0),abs(v1-sign*mag))
            compare.append(dict(stage=stage,body=body,error=error,oppositeError=opposite,
                                noOffsetError=no_offset))
        assert compare and min(q['error'] for q in compare)<=T
        assert min(q['oppositeError']for q in compare)>T
        if r['offsetAt']:
            assert min(q['noOffsetError']for q in compare)>T
        r['checks']=compare
    assert not source
    print(json.dumps(rows,sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
