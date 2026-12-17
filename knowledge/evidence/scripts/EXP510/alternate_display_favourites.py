"""EXP-510. Read literal favourite declarations and the save-code-5000 header."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (216,336,503,508)]
from lists import relation_lists,walk
from sketch_display_list import CLASS,HANDLE_CLASSES,tag,bounds,inputs,u16
from arrays import arrays
from virtual import recover
from display_handle_repeats import WIDTH,strings
from display_favourite_spans import NAME,WORDS
from ordinary_display_lists import trailer
from post_favourite_settings import IDENTITY,WIDE_EMPTY


def header(b,p,code,stop):
    if code==5000:
        if p+157>stop:
            return
        n=struct.unpack_from('<I',b,p+151)[0]
        q=p+370+4*n
        if n<=64 and q+2<=stop:
            return q,n
        return
    if code in WIDTH:
        return bounds(b,p,code)


def member(b,p,code,stop,j=None):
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
        nm=b[j+6:p]
        if not (nm.startswith(b'moDisplay') and nm.endswith(b'Dim_c')):
            return
        name=nm.decode('ascii')
    if not (base:=header(b,p,code,stop)):
        return
    h0,nv=base
    width=79 if code==5000 else WIDTH[code]
    hits=[]
    for h in (h0,h0+10):
        try:
            k,t=tag(b,h,stop)
        except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
            continue
        if t[2] not in ('class','declaration'):
            continue
        if t[2]=='declaration' and not t[3].startswith(HANDLE_CLASSES):
            continue
        for extra in ((0,4) if code in (8000,13000,16000) else (0,)):
            tt=strings(b,k+width+extra)
            if not tt:
                continue
            for delta in (310,318):
                f=tt[-1]+delta
                if f+10>=stop:
                    continue
                literal=b.startswith(NAME+WORDS,f)
                if literal:
                    tag_end=f+len(NAME)
                elif delta==310 and 0x8000<=u16(b,f)<0xffff and b.startswith(WORDS,f+2):
                    tag_end=f+2
                else:
                    continue
                end=tag_end+8
                if end+142>stop or not b.startswith(IDENTITY,end+70):
                    continue
                hits.append([j,p,name,nv,h0,h,k,t[2],extra,tt,f,tag_end,end])
    return hits[0] if len(hits)==1 else None


def report(root,maps,accepted):
    data=json.loads(lzma.decompress(accepted.read_bytes()))
    old={(d,i,p) for d,i,c,_,p,*_ in data['lists']}
    rows=[]
    counts=defaultdict(Counter)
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
            sketches=sorted(plain+[r[0] for r in more],key=lambda r:r[0])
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
                if p+14>=stop or (d,i,p) in old or not 1<=u16(b,p+12)<160:
                    continue
                g['nonemptyUnassignedList']+=1
                start,n=p+14,u16(b,p+12)
                try:
                    q,t=tag(b,start,stop)
                except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                    continue
                ss=b[q:q+23]
                found=[]
                for m in re.compile(re.escape(ss)).finditer(b,q,min(stop,p+18000)):
                    pos=m.start()
                    if found and pos-found[-1][1]>2750:
                        break
                    hit=member(b,pos,code,stop,start if pos==q else None)
                    if hit and hit[0]>=start:
                        found.append(hit)
                if found and found[0][0]==start:
                    g['firstRead']+=1
                    first=found[0]
                    g['firstLiteralFavourite']+=first[-2]-first[-3]>2
                    g['firstHandleClassLiteral']+=first[7]=='declaration'
                    g['firstFavouriteAt318']+=first[-3]-first[-4][-1]==318
                if len(found)!=n or found[0][0]!=start:
                    continue
                g['checkedLists']+=1
                g['members']+=n
                end=trailer(b,found[-1][-1],stop,code)
                g['followingTrailer']+=bool(end)
                ranges=[]
                for j,entry in enumerate(found):
                    a0,pos,name,nv,h0,h,k,typ,extra,tt,f,tag_end,footer=entry
                    next_entry=found[j+1][0] if j+1<n else end[0] if end else None
                    pos0=[q for q in (198,202,206,210,306,310,326,370)
                          if q<=(370 if code>=11000 else 326 if code>=9000 else 310)
                          and (next_entry is None or footer+q+4<=next_entry)
                          and b.startswith(WIDE_EMPTY,footer+q)]
                    g['literalFavourite']+=tag_end-f>2
                    g['handlePayloadPlusFour']+=extra==4
                    g['shiftedIdentity']+=sum(b.startswith(IDENTITY,footer+70+dx) for dx in (-2,2))
                    ranges.append([next_entry,pos0])
                rows.append([d,i,code,a,p,n,found,ranges,end])
    return dict(totals=sum(counts.values(),Counter()),
                byCode={c:v for c,v in counts.items() if v},lists=sorted(rows))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
