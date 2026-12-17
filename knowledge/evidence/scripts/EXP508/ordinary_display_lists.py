"""EXP-508. Read display lists after counted ordinary sketch relations."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (216,336,342,486,503)]
from lists import relation_lists,walk
from arrays import arrays
from virtual import recover
from sketch_display_list import display,SIGNATURE,tag,inputs,u16
from post_favourite_settings import IDENTITY,WIDE_EMPTY
from dimension_direction_tails import read_directions
from regions import group

WIDE=b'\xff\xfe\xff'
FOLLOWING=re.compile(b'[\x01\x02]\0\x01\0')
DECODED=(7000,8000,9000,10000,11000,12000,13000,14000,15000,16000,17000,18000,19000)


def trailer(b,end,stop,g):
    # Only compare the positions that align with independently mapped region lists.
    candidates=[]
    for m in FOLLOWING.finditer(b,end+342,min(stop,end+900)):
        x=m.start()-12
        q=x+88
        if q+82+40>=stop or not b.startswith(bytes(4),x) or not b.startswith(WIDE_EMPTY,q):
            continue
        r=q+82
        t=u16(b,r)
        if t==0:
            if b[r+2:r+28]!=bytes(26):
                continue
            count=None
        elif 0x8000<=t<0xffff:
            c=u16(b,r+4)
            try:
                _,regions,_,_=group(b,r,g,None if c==0xffff else c)
            except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                continue
            count=len(regions)
        else:
            continue
        candidates.append([x,q,r,count,u16(b,x+12)])
    return candidates[0] if len(candidates)==1 else None


def report(root,maps,earlier):
    avoid={(d,i,p) for d,i,c,p,*_ in json.loads(lzma.decompress(earlier.read_bytes()))['lists']}
    counts=defaultdict(Counter)
    result=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        g=counts[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            plain=list(arrays(b,code))
            extra,_=recover(b,code,plain)
            sketches=sorted(plain+[x[0] for x in extra],key=lambda x:x[0])
            seen=set()
            for idx,(a,z,*_) in enumerate(sketches):
                stop=sketches[idx+1][0] if idx+1<len(sketches) else len(b)
                if z+40>=stop or b[z:z+30]!=bytes(30):
                    continue
                try:
                    if b[z+30:z+38]==bytes(8):
                        p,_=relation_lists(b,z+38,code,stop)
                    else:
                        p,_,_=walk(b,z+30,code,stop)
                except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                    continue
                if p in seen or p+14>=stop:
                    continue
                seen.add(p)
                assert b[p:p+10]==bytes(10)
                if not 0x8000<=u16(b,p+10)<0xffff:
                    continue
                n=u16(b,p+12)
                g['closedOrdinaryLists']+=1
                g['emptyTaggedLists']+=n==0
                g['nonemptyTaggedLists']+=n>0
                if not 1<=n<=128 or code not in DECODED:
                    continue
                if (d,i,p) in avoid:
                    g['alreadyReadInEXP503']+=1
                    continue
                try:
                    q,t=tag(b,p+14,stop)
                except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                    continue
                if t[2] not in ('class','declaration'):
                    continue
                signature=b[q:q+23]
                g['previouslySeenForm3Prefix']+=bool(SIGNATURE.fullmatch(signature))
                members=[]
                for m in re.compile(re.escape(signature)).finditer(b,q,min(stop,p+18000)):
                    pos=m.start()
                    if members and pos-members[-1][1]>2750:
                        break
                    if r:=display(b,pos,code):
                        if r[0]>=p+14 and r[-1]<=stop:
                            members.append(r)
                g['firstDisplayMemberMatched']+=bool(members and members[0][0]==p+14)
                if len(members)!=n or members[0][0]!=p+14:
                    continue
                g['validatedLists']+=1
                g['members']+=n
                last=trailer(b,members[-1][-1],stop,code)
                g['followingSketchTrailer']+=bool(last)
                if last:
                    g['followingTrailFlag'+str(last[-1])]+=1
                    g['followingTrailNullRegion']+=last[-2] is None
                segments=[]
                for j,record in enumerate(members):
                    h0,h=record[4:6]
                    e=record[-1]
                    footer_end=members[j+1][0] if j+1<n else last[0] if last else None
                    g['identity']+=b.startswith(IDENTITY,e+70)
                    g['shiftedIdentity']+=sum(b.startswith(IDENTITY,e+70+dx) for dx in (-2,2))
                    g['handlePlusTen']+=h-h0==10
                    g['handlePayloadPlusFour']+=record[-4]==4
                    places=(198,202,206,210,306,310)
                    if code>=9000:places+=(326,)
                    if code>=11000:places+=(370,)
                    g['allExpectedEmptyFooterStrings']+=all(b.startswith(WIDE_EMPTY,e+x) for x in places)
                    if footer_end is not None:
                        g['checkedFooter']+=1
                        g['footerWidth'+str(footer_end-e)]+=1
                    segments.append([footer_end,places])
                result.append([d,i,code,a,p,n,members,segments,last])
    return dict(totals=sum(counts.values(),Counter()),
                byCode={c:v for c,v in counts.items() if v},lists=sorted(result))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
