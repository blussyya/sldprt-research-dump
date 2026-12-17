"""EXP-242. Compare saved display line-font keys with the document table."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP211'))
from definition import inputs, string, MGR, FONT, ENV


def table(b,a,width):
    p=a+len(MGR)
    count=struct.unpack_from('<H',b,p)[0]
    assert 1<=count<=64
    p+=2
    ref=None
    rr=[]
    for i in range(count):
        start=p
        p,use=string(b,p)
        assert use and use.isprintable()
        tag=p
        if i==0:
            assert b.startswith(FONT,p)
            p+=len(FONT)
        else:
            v=struct.unpack_from('<H',b,p)[0]
            if ref is None:
                ref=v
            assert 0x8000<=v<0xffff and ref==v
            p+=2
        name=p
        p,style=string(b,p)
        assert style and style.isprintable()
        assert p+width<=len(b)
        tail=b[p:p+width]
        rr.append((start,tag,name,p,p+width,use,style,tail))
        p+=width
    return rr,p


def choices(b,a):
    out=[]
    for width in (2,4,8):
        try:
            rows,z=table(b,a,width)
        except (AssertionError,IndexError,struct.error,ValueError):
            continue
        out.append((width,rows,z))
    return out


def main(root,maps,dest):
    visited=set()
    totals=Counter()
    by=defaultdict(Counter)
    patterns=defaultdict(Counter)
    ranges=[]
    failed=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in visited:
            continue
        visited.add(sha)
        ss={s['type']:s for s in f['streams'] if s['type'] in ('Definition','DisplayLists')}
        if len(ss)!=2:
            continue
        a,b=[ss[k]['data'] for k in ('Definition','DisplayLists')]
        p,q=a.find(MGR),b.find(MGR)
        if min(p,q)<0:
            continue
        g=by[code]
        g['pairedDeclarations']+=1
        combo=choices(a,p),choices(b,q)
        if not all(len(x)==1 for x in combo):
            failed.append([sha[:8],code,[len(x) for x in combo]])
            continue
        [(wa,ra,_)],[(wb,rb,z)]=combo
        g['compared']+=1
        g['definitionWidth.'+str(wa)]+=1
        g['displayWidth.'+str(wb)]+=1
        g['displayRecords']+=len(rb)
        g['environmentBefore']+=0<=b.find(ENV)<q
        g['environmentAfter']+=b.startswith(ENV,z+2)
        src=defaultdict(set)
        for _,_,_,_,_,u,s,tail in ra:
            src[u].add((s,tail))
        x=[(u,s) for _,_,_,_,_,u,s,_ in ra]
        y=[(u,s) for _,_,_,_,_,u,s,_ in rb]
        g['sameSetOfKeys']+=set(x)==set(y)
        g['sameOrderOfKeys']+=x==y
        for _,_,_,_,_,u,s,tail in rb:
            g['useInDefinition']+=u in src
            g['styleInDefinitionForUse']+=any(s==label for label,_ in src[u])
            g['tailInDefinitionForKeys']+=(s,tail) in src[u]
            patterns[wb][tail.hex()]+=1
            if wb==8:
                g['width8SentinelMinusOne']+=struct.unpack_from('<f',tail,2)[0]==-1
        ranges.append([sha,ss['DisplayLists']['id'],q,q+len(MGR),z,wb,[r[:5] for r in rb]])
    for g in by.values():
        totals.update(g)
    raw=json.dumps(sorted(ranges),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=totals,bySaveCode=by,suffixPatterns=patterns,failures=failed,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
