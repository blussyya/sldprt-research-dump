"""Read short naming frames before unassigned or independently framed bytes."""
from collections import defaultdict
import json
import lzma
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 203, 1142)]
from arrays import inputs
from feature_nodes import xml
from read_first_named_chamfer_group import MARK

S = struct.Struct('<4H2I')
H = struct.Struct('<HIII')
SHIFTS = (-4, -2, 0, 2, 4)


def name(b, end):
    if end < S.size or end + 16 > len(b):
        return
    tag, ctx, fr, doc, owner, stamp = S.unpack_from(b, end-S.size)
    if not (0x8000 <= tag < 0xffff and ctx < 0x7fff and
            0x8000 <= fr < 0xffff and 0 < doc < 0x7fff):
        return
    return dict(shortClass=tag, context=ctx, fr=fr, doc=doc, owner=owner, stamp=stamp)


def edges(b, owners):
    for m in MARK.finditer(b):
        end = m.start()-22
        if end<24 or m.end()+2>len(b):
            continue
        tag, a, c, k = H.unpack_from(b, end)
        if not (0x8000 <= tag < 0xffff and (a,c) in ((1,0),(0xffffffff,0xffffffff)) and
                1 <= k <= 4096 and b[m.end():m.end()+2] == bytes(2)):
            continue
        hits = []
        for n in (8, 12, 16, 20):
            x = end-n
            q = name(b,x)
            if q and q['owner'] in owners and 720_000_000 <= q['stamp'] <= 2_200_000_000:
                hits.append(x)
        if len(hits)==1:
            yield hits[0], end, 'typedNextEdge'


def main(root, maps, scope):
    target = defaultdict(list)
    if scope is not None:
        for f, i, a, z, after in json.loads(lzma.decompress(scope.read_bytes())):
            target[f,i].append((a,z,after))
    out=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        owners=None
        if scope is None:
            kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
            if kw is None:
                continue
            owners={int(e.get('id')) for e in xml(kw) if e.get('id') and e.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            terms=edges(b,owners) if scope is None else target.pop((h,i),[])
            for a,z,after in terms:
                q=name(b,a)
                assert q
                r=[struct.unpack_from('<3i',b,a+d) for d in SHIFTS]
                out.append(dict(file=h,code=c,stream=i,className='untypedShortTopologyName',
                                at=a-S.size,body=a-S.size+2,keyAt=a,outsideEnds=z,afterLabel=after,words=r,**q))
    assert not target
    u={}
    for x in out:
        k=x['file'],x['stream'],x['at']
        if k not in u or u[k]['outsideEnds']>x['outsideEnds']:
            u[k]=x
    return dict(rows=[u[k] for k in sorted(u)])


if __name__ == '__main__':
    root,maps,*rest=map(Path,sys.argv[1:])
    print(json.dumps(main(root,maps,rest[0] if rest else None),separators=(',',':')))
