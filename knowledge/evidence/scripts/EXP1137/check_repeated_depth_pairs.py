"""Test the fixed vector-copy offsets in the nine cap-checked extrusions."""
import json
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

T=1e-12


def main(root,maps,levels,*poses):
    W={}
    for r in json.loads(levels.read_text()):
        k=r['file'],r['stream'],r['owner']
        assert len(r['checks'])==1 and r['checks'][0]['error']<=1e-9
        W[k]=r
    normal={}
    for file in poses:
        for q in json.loads(file.read_text())['rows']:
            k=q['file'],q['stream'],q['owner']
            if k not in W:
                continue
            N=q['normal'];length=math.hypot(*N)
            assert abs(length-1)<=T
            N=[x/length for x in N]
            if k in normal:
                assert math.dist(N,normal[k])<=T
            normal[k]=N
    assert W.keys()==normal.keys()
    rows=[]
    for f in inputs(root,maps):
        h,code=f['sha'],f['version']
        if not any(d==h for d,_,_ in W):
            continue
        for s in f['streams']:
            i,b=s['id'],s['data']
            for k in [k for k in W if k[:2]==(h,i)]:
                r=W.pop(k);N=normal[k]
                offset=(389 if r['offsetAt']else 381)if code==16000 else 390
                at=r['depthAt']+offset
                assert b[at-24:at]==bytes(24)
                assert b[at:at+24]==b[at+24:at+48]
                V=struct.unpack_from('<3d',b,at)
                a=math.hypot(*V)
                depth=r['depthMetres']
                magnitude=abs(a-depth)
                dot=sum(n*v for n,v in zip(N,V))/a
                motion=r['farLevel']-r['nearLevel']
                forward=math.dist(V,[motion*x for x in N])
                backward=math.dist(V,[-motion*x for x in N])
                assert magnitude<=T
                rows.append(dict(file=h,stream=i,code=code,owner=r['owner'],at=at,depthAt=r['depthAt'],
                                 offset=offset,startOffset=bool(r['offsetAt']),signedDot=dot,
                                 errorMetres=magnitude,forwardErrorMetres=forward,
                                 backwardErrorMetres=backward,matchesMotion=forward<=T,
                                 matchesOpposite=backward<=T))
    assert not W and len(rows)==9
    print(json.dumps(sorted(rows,key=lambda r:(r['file'],r['stream'],r['owner'])),indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
