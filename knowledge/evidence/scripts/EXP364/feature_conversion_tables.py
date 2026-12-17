"""EXP-364. Read counted conversion tables in configuration manager streams."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (203,271)]
from display_handle_repeats import declaration,inputs,short,string,u16,u32
from feature_nodes import xml

CONVERT=declaration('moConvertFeatIds_c')
SURFACE=declaration('moSimpleSurfIdRep_c')
REFERENCE=declaration('moFR_c')
EMPTY=bytes.fromhex('fffeff00')


def read_tag(b,p,name):
    if b.startswith(name,p):
        return p+len(name)
    if p+2<=len(b) and short(b,p):
        return p+2
    return None


def check(b,p,code,ids):
    if p<0 or p+12>len(b):
        return None
    word1,word2,n=struct.unpack_from('<3I',b,p)
    if not 1<=n<=10000 or p+12+54*n+24>len(b):
        return None
    a=p+12
    end=a+30*n
    one=list(struct.iter_unpack('<7IH',b[a:end]))
    slot=one[0][2]
    if any(r[:5]!=(5,77,slot,word1,0) or r[6]!=1 for r in one):
        return None
    if u32(b,end)!=n:
        return None
    c=end+4
    stop=c+16*n
    two=list(struct.iter_unpack('<4I',b[c:stop]))
    if any(r[1:3]!=(0,1) for r in two):
        return None
    ids1={r[5] for r in one}
    ids2={r[3] for r in two}
    if ids1!=ids2 or len(ids1)!=n or len({r[0] for r in two})!=n or u32(b,stop)!=n:
        return None
    k=stop+4
    three_end=k+8*n
    if struct.unpack_from('<4I',b,three_end)!=(1,slot,slot,n):
        return None
    third=list(struct.iter_unpack('<2I',b[k:three_end]))
    x=three_end+16
    four=[]
    ids4=set()
    kinds=Counter()
    suffix_kinds=Counter()
    for _ in range(n):
        start=x
        u=read_tag(b,x+4,SURFACE)
        if u is None or u+2>len(b) or b[u:u+2]!=bytes(2):
            return None
        v=read_tag(b,u+2,REFERENCE)
        if v is None:
            return None
        x=v+(83 if code==15000 else 14)
        if x+2>len(b) or u32(b,start)!=u32(b,x-4):
            return None
        if u32(b,x-8)!=word2+(code==16000):
            return None
        if code==15000 and (u32(b,v+9)!=word1 or b[v+13:v+25]!=EMPTY*3):
            return None
        ids4.add(u32(b,start))
        kinds[u-start-4,v-u-2]+=1
        suffix_kinds[b[v:x-4]]+=1
        four.append([start,u,v,x])
    if ids1!=ids4:
        return None
    selector=u16(b,x)
    y=x+2
    if selector==1:
        y,text=string(b,y)
        if not text:
            return None
    elif selector!=0:
        return None
    footer=bytes(4)+bytes.fromhex('02000000')+bytes(4)+EMPTY+bytes(12)+bytes([255])*4
    if b[y:]!=footer:
        return None
    return [a,end,c,stop,k,three_end,x,y,len(b),n,four],dict(
        entries=n,numbersAbsentFromKeywords=len(ids1-ids),
        knownFeatureIDIntersection=len(ids1 & ids),
        firstTwoPositionalMatches=sum(u[5]==v[3] for u,v in zip(one,two)),
        firstToFourthPositionalMatches=sum(u[5]==u32(b,r[0]) for u,r in zip(one,four)),
        secondToFourthPositionalMatches=sum(v[3]==u32(b,r[0]) for v,r in zip(two,four)),
        fourthSuffixVariants=len(suffix_kinds),
        thirdRowVariants=[[a,b,n] for (a,b),n in sorted(Counter(third).items())],
        fourthClassTagWidths=[[a,b,n] for (a,b),n in sorted(kinds.items())])


def main(root,maps,dest):
    out=[]
    summaries=[]
    c=defaultdict(Counter)
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if code not in (15000,16000):
            continue
        ss={x['type']:x for x in f['streams']}
        keywords=ss.get('KeyWords',ss.get('KeyWords__ZLB'))
        ids={int(x.get('id')) for x in xml(keywords) if x.get('id')} if keywords else set()
        for s in f['streams']:
            if s['type']!='CMgr':
                continue
            b=s['data']
            for m in re.finditer(re.escape(CONVERT),b):
                g=c[code]
                g['declarations']+=1
                try:
                    q=check(b,m.end(),code,ids)
                except (ValueError,AssertionError,IndexError,UnicodeError,struct.error):
                    q=None
                if q is None:
                    continue
                spans,stats=q
                g['readThroughStreamEnd']+=1
                g['entriesPerTable']+=stats['entries']
                g['shiftedStartAccepted']+=sum(check(b,m.end()+k,code,ids) is not None for k in (-2,2))
                summaries.append([sha[:8],s['id'],code,stats])
                out.append([sha,s['id'],code,m.start(),m.end(),*spans])
    raw=json.dumps(sorted(out),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    totals=Counter()
    for v in c.values():
        totals.update(v)
    print(json.dumps(dict(totals=totals,byCode=c,archives=sorted(summaries),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
