"""Join checked measurement points with the preceding independent feature index."""
from bisect import bisect_right
from collections import defaultdict
import json
import lzma
from pathlib import Path
import re
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f'EXP{n}') for n in (183,195)]
from arrays import inputs
from parameters import candidates, features_tag, keyword


def main(root,maps,proof,out):
    rows=json.loads(lzma.decompress(proof.read_bytes()))['rows']
    wanted=defaultdict(list)
    for h,i,c,_,S0,F,*_ in rows:wanted[h,i].append((c,S0,F))
    outRows=[]
    for f in inputs(root,maps):
        h=f['sha']
        if not any(x==h for x,i in wanted):continue
        key=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
        K,_=keyword(key)
        for s in f['streams']:
            b,i=s['data'],s['id']
            G=wanted.pop((h,i),())
            if not G:continue
            cfg=int(re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',s['name'],re.I)[1])
            N=[(a,k) for a,z,k,n in candidates(b,features_tag(b)) if (k,n) in K]
            offsets=[a for a,k in N]
            for c,S0,F in G:
                pos=bisect_right(offsets,S0)-1
                assert pos>=0
                own=N[pos][1]
                prev=N[pos-1][1] if pos else None
                after=N[pos+1][1] if pos<len(N)-1 else None
                pts=[struct.unpack_from('<3d',b,F+j) for j in (-125,-101)]
                outRows.append([h,i,c,F,cfg,pts,[own,prev,after]])
    assert not wanted
    out.write_text(json.dumps(sorted(outRows),separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
