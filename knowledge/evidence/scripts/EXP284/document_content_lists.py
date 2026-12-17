"""EXP-284. Read the first two counted document content name lists."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (191,203,283)]
from document_content_strings import CLASS,MARK
from feature_nodes import inputs,xml
from manager import headers,string,u32


def pairs(b,p,n,cfg,gap=0):
    items = []
    if not 0<=n<=4096:
        return p,items
    for j in range(n):
        a=p
        if not b.startswith(MARK,p):
            break
        try:
            q,s = string(b,p)
            if s not in cfg or not b.startswith(MARK,q):
                break
            z,v = string(b,q)
        except (AssertionError,IndexError,UnicodeError,struct.error,ValueError):
            break
        items.append([a,q,z,cfg[s],v])
        p=z+(gap if j+1<n else 0)
    return p,items


def main(root,maps,dest):
    by=defaultdict(Counter)
    rows=[]
    exceptions=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        c=by[code]
        T={s['type']:s for s in f['streams']}
        s=T.get('SwDocContentMgrInfo')
        if s is None:
            continue
        i,b=s['id'],s['data']
        assert b.startswith(CLASS)
        a,_=string(b,len(CLASS))
        q,_=string(b,a+4)
        hdr,_=headers(T['CMgrHdr2']['data'],code)
        labels={r[6]:r[4] for r in hdr}
        keys=T.get('KeyWords',T.get('KeyWords__ZLB'))
        names={x.get('Name') for x in xml(keys) if x.get('Name')}
        count=u32(b,q+6)
        c['streams']+=1
        p,first=pairs(b,q+10,count,labels)
        if len(first)!=count or p+4>len(b):
            exceptions.append([d[:8],i,code,'first',len(first),count])
            continue
        c['firstLists']+=1
        c['firstPairs']+=count
        c['firstListsWithMultiplePairs']+=count>1
        c['firstPairsWithIndexedFeatureName']+=sum(r[-1] in names for r in first)
        c['firstPairNamesUnique']+=len({r[3] for r in first})==count
        if count>1:
            for shift in (2,4):
                _, other = pairs(b,q+10,count,labels,shift)
                c[f'firstPairsWithGap{shift}']+=len(other)==count
        count2=u32(b,p)
        z,second=pairs(b,p+4,count2,labels)
        if len(second)!=count2 or z+4>len(b):
            exceptions.append([d[:8],i,code,'second',len(second),count2])
            continue
        c['secondLists']+=1
        c['secondPairs']+=count2
        c['secondPairNamesUnique']+=len({r[3] for r in second})==count2
        c['secondCountEqualsConfigurationCount']+=count2==len(labels)
        c['nextWordEqualsConfigurationCount']+=u32(b,z)==len(labels)
        v,nxt=string(b,z+4)
        c['nextCStringIsConfiguration']+=nxt in labels
        second_empty=sum(not r[-1] for r in second)
        c['emptySecondListValues']+=second_empty
        rows.append([d,i,code,q+6,p,z,v,
                     [[x,y,k,id] for x,y,k,id,t in first],
                     [[x,y,k,id] for x,y,k,id,t in second]])
    C=Counter()
    for c in by.values():
        C.update(c)
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=C,byCode=by,exceptions=exceptions,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
