"""Check counted extension-indicator lists at independently typed region boundaries."""
from base64 import b64decode
from bisect import bisect_left
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import re
import struct
import sys

S=Path(sys.argv[1])
mode=sys.argv[2]
assert mode in ('original','net')
sys.path.insert(0,str(S/'EXP486'))
from regions import arrays,recover,chains,group,u16

P=defaultdict(list)
scope=json.load(open(sys.argv[3]))
for r in scope['rows']:
    P[r[0],r[1]].append(r)
old={}
for n,f in ((486,'original'),(499,'original')) if mode=='original' else ((499,'sldprt-net'),):
    for q in json.load(lzma.open(S/f'EXP{n}/{f}.json.xz'))['tables']:
        old[q[0],q[1],q[3]]=q
dec=struct.pack('<3H',65535,1,len(b'moExtensionLineIndicator_c'))+b'moExtensionLineIndicator_c'
errors=(AssertionError,IndexError,ValueError,struct.error,UnicodeError)
def parser(b,p,z):
    if not (0<=p<=z and z<=len(b) and b.startswith(dec,p)):
        return None
    q=p+len(dec)
    if q+4>z-24:return None
    owner,slot=struct.unpack_from('<2H',b,q)
    if not 0<owner<32767:return None
    pins=[[q,q+4,owner,slot]]
    q+=4
    tag=None
    while q<z-24:
        if q+6>z-24:return None
        t,o,j=struct.unpack_from('<3H',b,q)
        if not 0x8000<=t<0xffff or not 0<o<32767 or (tag is not None and t!=tag):
            return None
        if o!=owner:return None
        tag=t
        pins.append([q,q+6,o,j])
        q+=6
    if q!=z-24 or any(b[q:z]):return None
    return pins

L=json.load(open(S/'EXP785/verified-sketch-display.json'))
old_control=[t for row in L['rows'] for t in row.get('indicators',[])]
assert len(old_control)==4 and all(t[4]=='sgSketch' for t in old_control)
def short_rows(b,p,z,tag):
    if not (0<=p<=z-30 and z<=len(b) and (z-24-p)%6==0
            and not any(b[z-24:z])):
        return None
    rows=[]
    for q in range(p,z-24,6):
        x,o,j=struct.unpack_from('<3H',b,q)
        if x!=tag or not 0<o<32767 or rows and o!=rows[0][2]:
            return None
        rows.append([q,q+6,o,j])
    return rows

by_stream=defaultdict(list)
for k,r in old.items():
    by_stream[k[:2]].append(r)
counts=Counter();out=[];reuse=[]

for line in sys.stdin:
    h,code,streams=json.loads(line)
    for i,n,raw in streams:
        set0=P.pop((h,i),None)
        if set0 is None:continue
        b=b64decode(raw)
        seeds=[]
        for origin in by_stream[h[:8],i]:
            _,_,c0,z0,r0,*_=origin
            if z0>len(b) or c0!=code:continue
            p0=b.rfind(dec,max(0,z0-320),z0)
            if p0<4:continue
            items=parser(b,p0,z0)
            if not items or len(items)<2 or struct.unpack_from('<I',b,p0-4)[0]!=len(items):
                continue
            try:
                v0,rr0,*_=group(b,z0,c0,None if origin[6]=='literal' else u16(b,z0+4))
            except errors:continue
            if v0!=r0 or rr0!=origin[5]:continue
            seeds.append((p0,z0,u16(b,items[1][0])))
        for _,_,c,a,z,left,right,size in set0:
            counts['windows']+=1
            assert z<=len(b) and (size is None or size==len(b))
            if mode=='original':assert c==code
            if c!=code:
                counts['saveCodeDisagrees']+=1;continue
            r=old[h[:8],i,z]
            assert r[2]==c and r[3]==z
            if r[6]=='literal': p,rr,*_=group(b,z,c)
            else:
                assert r[6] in ('reused','derivedClassTag')
                p,rr,*_=group(b,z,c,u16(b,z+4))
            assert p==r[4] and rr==r[5]
            counts['typedRegionStarts']+=1
            found=[m.start()+a for m in re.finditer(re.escape(dec),b[a:z])]
            if not found:
                prior=[(p,z0,k) for p,z0,k in seeds if z0<=a]
                possible={k for _,_,k in prior}
                if len(possible)!=1:continue
                (tag0,)=possible
                counts['reuseEligibleSameStreamSeed']+=1
                matches=[]
                for nq in range(1,min(100,(z-a-24)//6)+1):
                    p0=z-24-6*nq
                    if p0-4<a or struct.unpack_from('<I',b,p0-4)[0]!=nq:continue
                    rs=short_rows(b,p0,z,tag0)
                    if rs:matches.append((p0,rs))
                if len(matches)!=1:continue
                p0,rs=matches[0]
                shifts=[short_rows(b,p0,z+d,tag0) is not None for d in (-4,-2,2,4)]
                assert not any(shifts)
                other=[short_rows(b,p0,z,tag0+d) is not None for d in (-2,-1,1,2)]
                assert not any(other)
                counts['reuseCheckedLists']+=1
                counts['reuseRecords']+=len(rs)
                reuse.append([h,i,c,a,z,p0,len(rs),prior,shifts,other,sha256(b).hexdigest()])
                continue
            counts['windowsWithDeclaration']+=1
            opts=[]
            for p0 in found:
                records=parser(b,p0,z)
                if records:opts.append((p0,records))
            if len(opts)!=1:
                counts['noUniqueCountedList']+=1;continue
            p0,records=opts[0]
            count=struct.unpack_from('<I',b,p0-4)[0]
            if count!=len(records):
                counts['countMismatch']+=1;continue
            stop=records[-1][1]
            control=[struct.unpack_from('<I',b,p0-4+d)[0]==len(records) for d in (-4,-2,2,4)]
            falseEnd=[parser(b,p0,z+d) is not None for d in (-4,-2,2,4)]
            counts['checkedLists']+=1
            counts['records']+=count
            counts['countShiftMatches']+=sum(control)
            counts['regionShiftMatches']+=sum(falseEnd)
            counts['nonBooleanSecondWords']+=sum(x[-1]>1 for x in records)
            if count>1:
                counts['strictlyDescendingSecondWords']+=all(a[-1]>b[-1] for a,b in zip(records,records[1:]))
                counts['multiRecordLists']+=1
            ordinary=list(arrays(b[:z],c)); additional,_=recover(b[:z],c,ordinary)
            tables=sorted(ordinary+[x[0] for x in additional],key=lambda v:v[1])
            p=bisect_left([v[1] for v in tables],a)-1
            overlaps=None
            if p>=0:
                own=tables[p]
                size=list(map(len,own[2:5]))
                hits=[sum(v[-1]<w for v in records) for w in size]
                candidates={v[3] for _,_,_,rs in rr for v in rs if v[3] is not None}
                overlaps=[own[0],own[1],size,hits,sum(v[-1] in candidates for v in records)]
                counts['nearestSketchArray']+=1
                counts['allFitNearestPointArray']+=hits[0]==count
                counts['allFitNearestLineArray']+=hits[1]==count
                counts['allFitNearestArcArray']+=hits[2]==count
            out.append([h,i,c,a,z,p0-4,p0,stop,count,control,falseEnd,overlaps,sha256(b).hexdigest()])
assert not P
print(json.dumps(dict(mode=mode,counts=dict(counts),rows=sorted(out),reuse=sorted(reuse),
  earlier7000TypedTargetChecks=len(old_control),missingPinnedFixture=scope.get('refusedNoFullPinnedFile',0)),
  sort_keys=True,separators=(',',':')))
