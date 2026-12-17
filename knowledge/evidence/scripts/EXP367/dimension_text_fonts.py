"""EXP-367. Read text and font fields in literal dimension annotation records."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (203,271)]
from display_handle_repeats import declaration,inputs,short,string

DIMENSION_TEXT=declaration('moDimText_c')
FONT=declaration('utCharFormat_c')
MARK=bytes.fromhex('fffeff')


def wchar(b,p):
    if not b.startswith(MARK,p):
        return None
    try:
        q,v=string(b,p)
    except (ValueError,AssertionError,IndexError,UnicodeError,struct.error):
        return None
    return (q,v) if all(x.isprintable() or x in '\t\r\n' for x in v) else None


def main(root,maps,out):
    stats=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            for m in re.finditer(re.escape(DIMENSION_TEXT),b):
                n=stats[c]
                n['textDeclarations']+=1
                p=m.end()
                t=wchar(b,p)
                if t is None:
                    continue
                q,_=t
                n['readText']+=1
                a=q+28
                if a+2>len(b):
                    continue
                if b.startswith(FONT,a):
                    x=a+len(FONT)
                    literal=True
                elif short(b,a):
                    x=a+2
                    literal=False
                else:
                    continue
                r=wchar(b,x)
                if r is None or not r[1]:
                    continue
                end,_=r
                z=end+(68 if c>=17000 else 64)
                if z>len(b):
                    continue
                px,py,pz,word=struct.unpack_from('<3dI',b,q)
                height,*_=struct.unpack_from('<d',b,end)
                abcd=struct.unpack_from('<4d',b,end+32)
                if not all(math.isfinite(u) for u in (px,py,pz,height,*abcd)):
                    continue
                ab,ac,ba,bc=abcd
                n['textAndFont']+=1
                n['declaredFont']+=literal
                n['shortFont']+=not literal
                n['planarTriples']+=pz==0
                n['headingOne']+=word==1
                n['positiveHeightValue']+=height>0
                n['identityMatrix']+=abcd==(1.,0.,0.,1.)
                n['orthonormal2x2']+=max(abs(ab*ab+ac*ac-1),abs(ba*ba+bc*bc-1),abs(ab*ba+ac*bc))<1e-12
                n['longTailWord400']+=z-end==68 and struct.unpack_from('<I',b,z-4)[0]==400
                n['shiftedFontCString']+=sum(wchar(b,x+k) is not None for k in (-2,2))
                rows.append([d,s['id'],c,m.start(),p,q,a,x,end,z,literal])
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    out.write_bytes(gzip.compress(raw,mtime=0))
    total=Counter()
    for n in stats.values():
        total.update(n)
    print(json.dumps(dict(totals=total,byCode=stats,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
