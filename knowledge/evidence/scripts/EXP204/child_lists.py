"""EXP-204. Check child-list variants in feature nodes that did not parse."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP203'))
from feature_nodes import MARK, body, candidates, features_tag, history, inputs, string, u32, xml


def list_refs(b,q,stop):
    n=struct.unpack_from('<H',b,q)[0]
    if n>1024:
        return
    q+=2
    tags=[]
    for _ in range(n):
        if q+2>stop:
            return
        tag=struct.unpack_from('<H',b,q)[0]
        if tag<0x7fff:
            tags.append([q,q+2,tag])
            q+=2
        elif tag==0x7fff and q+6<=stop and u32(b,q+2)<0x80000000:
            tags.append([q,q+6,u32(b,q+2)])
            q+=6
        else:
            return
    return q,tags


def candidates2(b,z,stop,code):
    p=z+4
    if 6000<=code<10000:
        points=[('transitional',p+6)]
    elif code>=10000:
        p,_=string(b,p)
        points=[('modern',p+6),('short',p)]
    else:
        points=[('early',p+2)]
    for label,q in points:
        result=list_refs(b,q,stop)
        if result is None:
            continue
        base,tags=result
        if base+47>stop or not b.startswith(MARK,base+47):
            continue
        t,_=string(b,base+47)
        if t+56>stop or b[t+54:t+56]!=b'\x02\0' or b[t+42:t+46]!=b'\xff'*4:
            continue
        version,datecode=u32(b,base+29),u32(b,base+41)
        yield [label,q,base,t,t+56,tags,version,datecode]


def main(root,maps,out):
    by_code=defaultdict(Counter)
    layouts=Counter()
    seen=set()
    rows=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        g=by_code[code]
        streams={s['type']:s for s in f['streams']}
        names={(int(x.get('id')),x.get('Name'))
               for x in xml(streams.get('KeyWords',streams.get('KeyWords__ZLB')))
               if x.get('id') and x.get('Name')}
        if not names:
            continue
        pairs,_=history(streams['History'])
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            ns=[(a,z,i,n) for a,z,i,n in candidates(b,features_tag(b)) if (i,n) in names]
            for j,(a,z,ident,name) in enumerate(ns):
                stop=ns[j+1][0] if j+1<len(ns) else len(b)
                try:
                    old,_=body(b,z,stop,code)
                except (AssertionError,UnicodeError,IndexError,struct.error):
                    old=None
                try:
                    opts=list(candidates2(b,z,stop,code))
                except (AssertionError,UnicodeError,IndexError,struct.error):
                    opts=[]
                if old is not None:
                    g['previous']+=1
                    if not any(x[4]==old[3] for x in opts):
                        g['previousBoundaryNotRetained']+=1
                    continue
                g['previouslyUnresolved']+=1
                if len(opts)!=1:
                    g['noUniqueLayout']+=1
                    continue
                label,q,p,t,end,tags,v,d=opts[0]
                if (v,d) not in pairs:
                    g['historyPairMissing']+=1
                    continue
                g['newNodes']+=1
                g['newBytesAfterId']+=end-z
                g['shortRefs']+=sum(k-x==2 for x,k,_ in tags)
                g['wideRefs']+=sum(k-x==6 for x,k,_ in tags)
                g['nextU16Control']+=b[t+56:t+58]==b'\x02\0'
                layouts[label]+=1
                rows.append([sha,s['id'],a,z,label,q,p,t,end,ident,tags,[v,d]])
    total=Counter()
    for a in by_code.values():
        total.update(a)
    data=json.dumps(rows,separators=(',',':')).encode()
    out.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(files=len(seen),totals=total,byCode=by_code,layouts=layouts,
                          rangesSHA256=hashlib.sha256(data).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
