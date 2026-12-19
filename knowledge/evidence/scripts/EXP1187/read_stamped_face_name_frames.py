"""Read compact name frames from the short tags and document owner."""
from pathlib import Path
from itertools import chain
import json
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 203)]
from arrays import inputs
from feature_nodes import xml

SHORT = re.compile(rb'(?=(.[\x80-\xff]\x00\x00.[\x80-\xff]))', re.S)
P = struct.Struct('<4H2I')
LITERAL = re.compile(rb'\xff\xff\x01\x00(..)(mo[A-Za-z_0-9]{1,48}(?:SurfIdRep|FaceIdRep)_c)',re.S)
L = struct.Struct('<3H2I')

W = struct.Struct('<4i')
D = (-4, -2, 0, 2, 4)


def spans(b, owners):
    for m in SHORT.finditer(b):
        p=m.start()
        if p+36>len(b):
            break
        tag,ctx,fr,doc,owner,stamp=P.unpack_from(b,p)
        if tag==65535 or fr==65535 or not 0<doc<0x7fff or owner not in owners:
            continue
        if not 720_000_000<=stamp<=2_200_000_000:
            continue
        yield p, p+16, tag, ctx, fr, doc, owner, stamp, None


def literals(b, owners):
    for m in LITERAL.finditer(b):
        p=m.end()
        if p+34>len(b) or int.from_bytes(m[1],'little')!=len(m[2]):
            continue
        ctx,fr,doc,owner,stamp=L.unpack_from(b,p)
        if ctx or not 0x8000<=fr<0xffff or not 0<doc<0x7fff or owner not in owners:
            continue
        if not 720_000_000<=stamp<=2_200_000_000:
            continue
        yield m.start(), p+14, None, ctx, fr, doc, owner, stamp, m[2].decode('ascii')



def main(root, maps, output, compact_only=False):
    count=0
    with output.open('w') as out:
        out.write('{"rows":[')
        for f in inputs(root,maps):
            h,c=f['sha'],f['version']
            kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
            try:
                owners={int(e.get('id')) for e in xml(kw) if e.get('id') and e.get('Name')}
            except Exception:
                continue
            if not owners:
                continue
            for s in f['streams']:
                if s['type']!='Config-N-ResolvedFeatures':
                    continue
                i,b=s['id'],s['data']
                literal_rows = () if compact_only else literals(b,owners)
                for p,a,t,ctx,fr,doc,owner,stamp,decl in chain(literal_rows,spans(b,owners)):
                    q=dict(file=h,code=c,stream=i,className='untypedShortTopologyName',at=p,body=p+2,keyAt=a,
                           owner=owner,stamp=stamp,shortClass=t,context=ctx,doc=doc,fr=fr,
                           declaration=decl,words=[W.unpack_from(b,a+d) for d in D],outsideEnds=min(a+16,len(b)))
                    if count:
                        out.write(',')
                    out.write(json.dumps(q,separators=(',',':')))
                    count+=1
        out.write(']}\n')
    print(count)

if __name__=='__main__':
    args = [x for x in sys.argv[1:] if x != '--compact-only']
    main(*map(Path,args),compact_only='--compact-only' in sys.argv[1:])
