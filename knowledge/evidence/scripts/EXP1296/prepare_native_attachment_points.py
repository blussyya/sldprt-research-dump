"""Pass just the checked attachment points to the local native-vertex comparison."""
from collections import defaultdict
import json
import lzma
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs


def main(root,maps,proof,out):
    data=json.loads(lzma.decompress(proof.read_bytes())if proof.suffix=='.xz'else proof.read_bytes())
    wanted=defaultdict(list)
    for h,i,c,_,S,F,*_ in data['rows']:
        wanted[h,i].append((S,F,c))
    rows=[]
    for f in inputs(root,maps):
        h=f['sha']
        for s in f['streams']:
            i=s['id']
            qq=wanted.pop((h,i),())
            if not qq:
                continue
            m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',s['name'],re.I)
            cfg=int(m[1])if m else None
            for S,F,c in qq:
                b=s['data']
                pts=[struct.unpack_from('<3d',b,F+k)for k in(-125,-101)]
                rows.append([h,i,c,F,cfg,pts])
    assert not wanted
    out.write_text(json.dumps(sorted(rows),separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
