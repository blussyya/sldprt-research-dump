"""EXP-347. Read the nested variants of a literal reference-dimension handle."""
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
from display_handle_repeats import WIDTH,declaration,inputs,short,string,u32

OUTER=declaration('moRefDimHandle_c')
INNER=[(declaration('moRefDim1E_c'),'1E'),(declaration('moRefDim2E_c'),'2E')]
PARAM=[(declaration('moLengthParameter_c'),'length'),(declaration('moAngleParameter_c'),'angle')]


def parse_scalar(b,p,code):
    if p+6>len(b) or not short(b,p) or b[p+2:p+5]!=b'\xff\xfe\xff':
        return None
    try:
        q,name=string(b,p+2)
    except (AssertionError,UnicodeError,struct.error,IndexError):
        return None
    if re.fullmatch('RD[0-9]+',name) is None or q+12>len(b):
        return None
    if b[q:q+7]!=bytes(7) or b[q+7] not in (0x40,0x50) or b[q+8:q+12]!=bytes([255])*4:
        return None
    tail=bytes(2 if code<9000 else 6) if code<10000 else bytes(4)+b'\xff\xfe\xff\x00'+bytes(2)
    a=q+12+len(tail)
    if a+8>len(b) or b[q+12:a]!=tail or not math.isfinite(struct.unpack_from('<d',b,a)[0]):
        return None
    return q,a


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
            b=s['data']
            for m in re.finditer(re.escape(OUTER),b):
                c=by[code]
                p=m.end()
                q=p+WIDTH[code]-12
                c['literalHandles']+=1
                targets=[(q+len(decl),name,decl) for decl,name in INNER if b.startswith(decl,q)]
                if len(targets)!=1:
                    continue
                n,name,decl=targets[0]
                c['nested'+name]+=1
                c['shiftedNested']+=sum(b.startswith(decl,q+j) for j in (-2,2))
                if n+12>len(b):
                    continue
                mode=u32(b,n)
                c['selector'+str(mode)]+=1
                mini=None
                c['readThroughSelector']+=1
                if mode==1:
                    classes=[(n+4+len(cl),kind) for cl,kind in PARAM if b.startswith(cl,n+4)]
                    if len(classes)==1:
                        t,kind=classes[0]
                    elif short(b,n+4):
                        t,kind=n+6,'short'
                    else:
                        t,kind=None,None
                    r=parse_scalar(b,t,code) if t is not None else None
                    if r is not None:
                        name_end,val=r
                        mini=[kind,t,name_end,val]
                        c['scalar'+kind.capitalize()]+=1
                if mode==2:
                    aa,bb=struct.unpack_from('<2I',b,n+4)
                    mini=['twoWords',aa,bb,n+12]
                    c['twoWordsNonzero']+=bool(aa and bb)
                rows.append([f['sha'],s['id'],code,m.start(),p,q,n,mode,mini])
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    total=Counter()
    for c in by.values():
        total.update(c)
    print(json.dumps(dict(totals=total,byCode=by,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
