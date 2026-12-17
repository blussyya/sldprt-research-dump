"""EXP-285. Check the external sketch-reference form with a CString at byte 52."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,188,192,199,203)]
from arrays import arrays,u16,u32
from feature_nodes import inputs
from references import archive,tag
from source_refs import ENTITY,NUMBER,body_width,candidates,features_tag,indexed_sketches,object_ranges
from virtual import recover

MARK=bytes.fromhex('c7cfffffc7cfffff00000000')


def main(root,maps,dest):
    by=defaultdict(Counter)
    spans=[]
    versions=Counter()
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        c=by[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=s['data'],s['id']
            base=list(arrays(b,code))
            expanded,_=recover(b,code,base)
            rows=sorted([*base,*(r for r,*_ in expanded)],key=lambda r:r[0])
            id_by_name,_=indexed_sketches(b,rows,list(candidates(b,features_tag(b))))
            for a,z,tags,q,n,name in object_ranges(b,rows,code):
                m=NUMBER.fullmatch(name)
                if m is None:
                    continue
                label,_,owner=m.groups()
                family=ENTITY.get(label)
                if family is None or owner not in id_by_name:
                    continue
                x=q+body_width(code)
                if x+8>n or u32(b,x) not in id_by_name[owner]:
                    continue
                try:
                    e, t=tag(b,x+8,n)
                except (AssertionError,IndexError,UnicodeError,struct.error):
                    continue
                if t[2] not in ('declaration','class','wideClass'):
                    continue
                if e+6>n or u32(b,e+2)!=0xffffffff:
                    continue
                p=e+(10 if code>=7000 else 6)+10
                if p>n:
                    continue
                c['independentSourceIdAndHandle']+=1
                c['candidateTailPlusEight']+=p+60==n and b.startswith(MARK,p+18)
                c['candidateTailMinusEight']+=p+44==n and b.startswith(MARK,p+18)
                if n-p!=52:
                    continue
                c['nameAt52']+=1
                result=archive(b,a,z)[-1]
                if not result or result[:4]!=[p+18,p+26,p+30,2] or not b.startswith(MARK,p+18):
                    c['nameAt52ButMarkerDidNotMatch']+=1
                    continue
                version=u32(b,p+30)
                c['accepted']+=1
                c[family+'Names']+=1
                c['actualVersionOlder']+=0<version<code
                c['actualVersionEqualsSaveCode']+=version==code
                c['actualVersionZero']+=version==0
                versions[code,version]+=1
                assert b[n:n+3]==bytes.fromhex('fffeff')
                spans.append([sha,i,code,a,p,n,z,family,version])
    total=Counter()
    for c in by.values():
        total.update(c)
    raw=json.dumps(sorted(spans),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=total,byCode=by,
                          versions=[[*v,n] for v,n in sorted(versions.items())],
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
