"""EXP-261. Check single-entity relation lists before counted pair lists."""
import collections
import gzip
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP193'))
from relations import relation, inputs, u16

MARK=re.compile(rb'(?=\xff\xff\xff\xff)')


def main(root,maps,pair_path,dest):
    raw=gzip.decompress(pair_path.read_bytes())
    scope=collections.defaultdict(set)
    for d,i,code,a,*_ in json.loads(raw):
        scope[d,i].add(a)
    counts=collections.Counter()
    by_code=collections.defaultdict(collections.Counter)
    types=collections.Counter()
    rows=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        c=by_code[code]
        for s in f['streams']:
            i,b=s['id'],s['data']
            if (d,i) not in scope:
                continue
            by_end=collections.defaultdict(list)
            for h in MARK.finditer(b):
                a=h.start()-8
                if a<2 or a+42>=len(b):
                    continue
                try:
                    p,k,off,hs=relation(b,a,code,1)
                except (AssertionError, IndexError, ValueError,struct.error):
                    continue
                by_end[p].append([a,p,k,off,hs])
            for q in sorted(scope[d,i]):
                c['pairLists']+=1
                p=q
                rr=[]
                options=[]
                while len(by_end[p])==1:
                    r=by_end[p][0]
                    t=r[0]
                    if t<=2 or len(rr)>=4096:
                        break
                    p=t
                    rr.append(r)
                    n=len(rr)
                    if u16(b,p-2)==n:
                        options.append((p-2,n))
                if len(options)!=1:
                    if not rr and b[q-2:q]==bytes(2):
                        c['zeroWordBeforePairCount']+=1
                    elif rr:
                        c['noUniquePrecedingList']+=1
                    continue
                a,n=options[0]
                c['oneEntityLists']+=1
                c['oneEntityRecords']+=n
                c['oneEntityBytes']+=q-a
                seq=list(reversed(rr[:n]))
                assert seq[0][0]==a+2 and seq[-1][1]==q
                for _,_,k,off,_ in seq:
                    types[k]+=1
                    c['typeOffset.'+str(off)]+=1
                rows.append([d,i,code,a,q,seq])
    for c in by_code.values():
        counts.update(c)
    data=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=counts,byCode=by_code,kinds=types,
                          rangesSHA256=hashlib.sha256(data).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
