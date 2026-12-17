"""EXP-266. Check matching component and topology prefixes at short class tags."""
import collections
import gzip
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/'EXP199'),str(BASE/'EXP203')]
from feature_nodes import inputs
from source_refs import body_width

FF=bytes([255])*16
KEY=struct.pack('<dd',1e100,1e100)


def u16(b,p):
    return struct.unpack_from('<H',b,p)[0]


def short(t):
    return 0x8000<=t<65535


def component(b,q,w):
    a=q-3-w
    if a<2 or b[q-3]!=0 or not short(u16(b,a-2)) or u16(b,a)!=2:
        return None
    if w>=67 and b[a+43:a+59]!=FF:
        return None
    return a


def main(root,maps,comp_path,dest):
    witness=collections.defaultdict(dict)
    old=[]
    for d,i,code,k,a,p,q,r,z,pp,kind,t,*_ in json.load(gzip.open(comp_path)):
        if short(t):
            key=d,i
            old.append((key,pp))
            prev=witness[key].get(t)
            if prev is None:
                witness[key][t]=k
            elif prev!=k:
                witness[key][t]='ambiguous'
    expected=set(old)
    counts=collections.Counter()
    by_code=collections.defaultdict(collections.Counter)
    known_kind=collections.Counter()
    rows=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        c=by_code[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            w=body_width(code)
            for hit in re.finditer(re.escape(KEY),b):
                q=hit.start()-20
                if q<6 or q+38>len(b):
                    continue
                one,zero,kind=struct.unpack_from('<III',b,q)
                if (one,zero) not in ((1,0),(0xffffffff,0xffffffff)) or not 1<=kind<=38:
                    continue
                if u16(b,q+36)!=0:
                    continue
                c['doubleSentinelPrefixes']+=1
                t=u16(b,q-2)
                if not short(t):
                    continue
                c['shortReferenceTag']+=1
                a=component(b,q,w)
                if a is None:
                    continue
                c['componentPlusRef']+=1
                c['shiftComponentWidthPlusTwo']+=component(b,q,w+2) is not None
                c['shiftComponentWidthMinusTwo']+=component(b,q,w-2) is not None
                key=d,i
                if (key,q) in expected:
                    c['priorShortTagJoinsRetained']+=1
                role=witness.get(key,{}).get(t)
                if role is not None:
                    known_kind[role]+=1
                rows.append([d,i,code,a-2,a,q-3,q-2,q,q+38,kind,t,u16(b,a-2),role])
    for c in by_code.values():
        counts.update(c)
    counts['priorShortTagJoins'] = len(expected)
    data=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=counts,byCode=by_code,roles=known_kind,
                          rangesSHA256=hashlib.sha256(data).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
