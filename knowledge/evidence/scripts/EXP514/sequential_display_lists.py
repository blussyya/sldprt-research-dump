"""EXP-514. Walk display-list siblings through longer and mixed lists."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (216,336,503,508,510)]
from lists import relation_lists,walk
from arrays import arrays
from virtual import recover
from sketch_display_list import CLASS,HANDLE_CLASSES,tag,inputs,u16
from display_handle_repeats import WIDTH,strings
from display_favourite_spans import WORDS
from ordinary_display_lists import trailer
from post_favourite_settings import IDENTITY,WIDE_EMPTY
from alternate_display_favourites import header,member


def short_long_favourite(b,p,code,stop,j=None):
    if j is None:
        j=b.rfind(CLASS,max(0,p-65),p)
        if j<0 or j+6+u16(b,j+4)!=p:
            j=p-2
    if j<2 or j+2>p:
        return
    if j==p-2:
        if not 0x8000<=u16(b,j)<0xffff:
            return
        name=None
    else:
        raw=b[j+6:p]
        if not raw.startswith(b'moDisplay') or not raw.endswith(b'Dim_c'):
            return
        name=raw.decode('ascii')
    if not (base:=header(b,p,code,stop)):
        return
    h0,nv=base
    results=[]
    width=79 if code==5000 else WIDTH[code]
    for h in (h0,h0+10):
        try:
            k,tt=tag(b,h,stop)
        except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
            continue
        st=tt[2]
        if st not in ('class','declaration'):
            continue
        if st=='declaration' and not tt[3].startswith(HANDLE_CLASSES):
            continue
        for ext in ((0,4) if code in (8000,13000,16000) else (0,)):
            ss=strings(b,k+width+ext)
            if not ss:
                continue
            f=ss[-1]+318
            if f+152>stop:
                continue
            if 0x8000<=u16(b,f)<0xffff and b.startswith(WORDS,f+2) and b.startswith(IDENTITY,f+80):
                results.append([j,p,name,nv,h0,h,k,st,ext,ss,f,f+2,f+10])
    return results[0] if len(results)==1 else None


def checked_member(b,p,code,stop,j=None):
    a=member(b,p,code,stop,j)
    z=short_long_favourite(b,p,code,stop,j)
    if not (a and z):
        return a or z


def read(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def report(root,maps,ordinary,alternate):
    old={(r[0],r[1],r[4]) for path in (ordinary,alternate) for r in read(path)['lists']}
    counts=defaultdict(Counter)
    result=[]
    incomplete=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        if code not in WIDTH and code!=5000:
            continue
        g=counts[code]
        for sf in f['streams']:
            if sf['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=sf['id'],sf['data']
            plain=list(arrays(b,code))
            more,_=recover(b,code,plain)
            sketches=sorted(plain+[v[0] for v in more],key=lambda r:r[0])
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
                if p+14>=stop or (d,i,p) in old or not 1<=u16(b,p+12)<=150:
                    continue
                g['notInEarlierDisplayLists']+=1
                begin,n=p+14,u16(b,p+12)
                try:
                    q,_=tag(b,begin,stop)
                except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                    continue
                if not (first:=checked_member(b,q,code,stop,begin)):
                    continue
                steps=[first]
                while len(steps)<n:
                    footer=steps[-1][-1]
                    found=[]
                    for v in range(footer+260,min(footer+1100,stop-370,len(b)-400)):
                        if b[v:v+8]!=bytes(8):
                            continue
                        try:
                            rr=checked_member(b,v,code,stop)
                        except (IndexError,UnicodeError,ValueError,struct.error):
                            continue
                        if rr is not None:
                            found.append(rr)
                    if len(found)!=1:
                        g['missingNextMember']+=not found
                        g['multipleFollowingMembers']+=len(found)>1
                        break
                    steps.append(found[0])
                if len(steps)!=n:
                    incomplete.append([d,i,code,a,p,n,steps])
                    continue
                g['listsWithEveryMember']+=1
                g['members']+=n
                g['endBeyondEarlierWindow']+=steps[-1][1]>=p+18000
                end=trailer(b,steps[-1][-1],stop,code)
                g['followingTrailer']+=bool(end)
                ranges=[]
                for j,r in enumerate(steps):
                    foot=r[-1]
                    after=steps[j+1][0] if j+1<n else end[0] if end else None
                    possible=[x for x in (198,202,206,210,306,310,326,370)
                         if (after is None or foot+x+4<=after) and b.startswith(WIDE_EMPTY,foot+x)]
                    g['differentMemberPrefix']+=b[r[1]:r[1]+23]!=b[first[1]:first[1]+23]
                    g['favouriteGap318']+=r[-3]==r[-4][-1]+318
                    g['shortFavouriteGap318']+=r[-3]==r[-4][-1]+318 and r[-2]==r[-3]+2
                    g['shiftedIdentity']+=sum(b.startswith(IDENTITY,foot+70+dx) for dx in (-2,2))
                    ranges.append([after,possible])
                result.append([d,i,code,a,p,n,steps,ranges,end])
    return dict(totals=sum(counts.values(),Counter()),
                byCode={c:v for c,v in counts.items() if v},
                lists=sorted(result),incomplete=sorted(incomplete))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
