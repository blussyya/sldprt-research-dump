"""EXP-346. Locate the serialized angle inside displayed angular dimensions."""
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
from display_handle_repeats import WIDTH,bounds,declaration,inputs,short,string,strings,u32

DISPLAY=declaration('moDisplayAngularDim_c')
HANDLE=declaration('moFeatureDimHandle_c')
ANGLE=declaration('AngleDim_c')
PARAM=declaration('moAngleParameter_c')


def angle_value(b,p,code):
    if p+6>len(b) or not short(b,p) or b[p+2:p+5]!=b'\xff\xfe\xff':
        return None
    try:
        n,name=string(b,p+2)
    except (AssertionError,UnicodeError,struct.error,IndexError):
        return None
    if re.fullmatch('D[0-9]+',name) is None or n+12>len(b):
        return None
    if b[n:n+7]!=bytes(7) or b[n+7] not in (0x40,0x50) or b[n+8:n+12]!=bytes([255])*4:
        return None
    tail=bytes(2 if code<9000 else 6) if code<10000 else bytes(4)+b'\xff\xfe\xff\x00'+bytes(2)
    a=n+12+len(tail)
    if a+8>len(b) or b[n+12:a]!=tail:
        return None
    value=struct.unpack_from('<d',b,a)[0]
    if not math.isfinite(value):
        return None
    return n,a


def main(root,maps,dest):
    rows=[]
    by=defaultdict(Counter)
    for f in inputs(root,maps):
        code=f['version']
        if code not in WIDTH:
            continue
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            c=by[code]
            b=s['data']
            for m in re.finditer(re.escape(DISPLAY),b):
                r=bounds(b,m.end(),code)
                if r is None:
                    continue
                c['literalDisplay']+=1
                h,views=r
                if b[h:h+len(HANDLE)]==HANDLE:
                    p=h+len(HANDLE)
                elif short(b,h):
                    p=h+2
                else:
                    continue
                a=p+WIDTH[code]-12
                if b[a:a+len(ANGLE)]!=ANGLE:
                    continue
                c['checkedAngleDeclaration']+=1
                c['shiftedAngleDeclaration']+=sum(b[a+j:a+j+len(ANGLE)]==ANGLE for j in (-2,2))
                q=a+len(ANGLE)
                if b[q:q+4]!=b'\x01\0\0\0' or b[q+4:q+4+len(PARAM)]!=PARAM:
                    continue
                param=q+4+len(PARAM)
                r=angle_value(b,param,code)
                if r is None:
                    c['uncheckedValueLayout']+=1
                    continue
                name,value=r
                c['angleValues']+=1
                c['withLiteralOuterHandle']+=p-h>2
                raw=b[value:value+8]
                num=struct.unpack('<d',raw)[0]
                c['nonzeroAngles']+=num!=0
                width=289 if code<9000 else 293 if code==9000 else 299
                opts=[]
                for w in (width,width-72):
                    tx=strings(b,a+w)
                    if tx is None:
                        continue
                    x=tx[-1]+298
                    if num!=0 and b[x:x+8]==raw:
                        opts.append((tx,x))
                evidence=None
                if len(opts)==1:
                    tx,x=opts[0]
                    c['firstDuplicate']+=1
                    c['shorterStrings']+=tx[0]-a==width-72
                    c['shiftedDuplicate']+=sum(b[x+j:x+8+j]==raw for j in (-2,2))
                    c['anotherDuplicate24Earlier']+=b[x-24:x-16]==raw
                    evidence=[tx,x]
                rows.append([f['sha'],s['id'],code,m.start(),m.end(),h,p,a,q,param,name,value,evidence])
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    total=Counter()
    for c in by.values():
        total.update(c)
    print(json.dumps(dict(totals=total,byCode=by,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
