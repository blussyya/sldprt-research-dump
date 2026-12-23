from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from struct import unpack_from,error
from xml.etree import ElementTree as ET
import json,lzma,re,struct,sys,zlib

S,mode,inpath=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
sys.path[:0]=[str(S/'EXP362'),str(S/'EXP268'),str(S/'EXP1281')]
from topology_naming_rows import indexed_seconds
import check_config_light_children as L
from cross_archive_naming import anchors
q=(S/'EXP2149/check.py').read_text()
exec(q[q.index('def keywords'):q.index('hist=')])
W=defaultdict(list);scope=json.loads(inpath.read_bytes())
if mode=='original':
    for h,i,c,a,z,_,_,n,_ in scope['rows']:W[h,i].append((c,a,z,n))

pairs=defaultdict(list)
P=json.load(lzma.open(S/'EXP1645/proof.json.xz'))['proposed']
for h,i,a,z,role in P:
    if role=='componentProperties.nativeBodyAtomLE32':
        assert z==a+4 and [h,i,z,z+4,'componentProperties.nativeFaceNodeIdLE32'] in P
        pairs[h,i].append(a)
rx=re.compile(r'(?:Contents/)?Config-(\d+)(-ResolvedFeatures)?',re.I)
def link(b,i):
    if not 0<=i<=len(b)-12:return
    t,d,k,s=unpack_from('<HHII',b,i)
    if 32768<=t<65535 and d<32767 and 0<k<65536 and 700_000_000<=s<=2_000_000_000:
        return (t,d),(k,s)
def rooted(b,c,N):
    ids={i for i,_ in N}
    A=list(anchors(b,ids))
    try: ix=indexed_seconds(b,c,N)
    except (AssertionError,IndexError,ValueError,error): ix={}
    clock={(i,v) for i,vs in ix.items() for v in vs}
    Q={(i,s) for _,_,_,_,i,s in A}
    R=defaultdict(set)
    for _,q,t,d,i,s in A:
        assert link(b,q)==((t,d),(i,s))
        R[b[q-4:q+12]].add(q-4)
    return clock|Q,R,clock
C=Counter(); hits=[];by=defaultdict(Counter);files=set()
for h,c,streams in map(json.loads,sys.stdin):
    N=set(); configs={}; rfs={}
    for slot,name,b64 in streams:
        b=b64decode(b64)
        if re.fullmatch(r'(?:(?:Contents|swXmlContents)/)?KeyWords(?:__ZLB)?',name,re.I):
            try:N.update(keywords(b,name) or ())
            except (ET.ParseError,ValueError,zlib.error):pass
        if (m:=rx.fullmatch(name)):
            D=rfs if m[2] else configs
            k=int(m[1]); assert k not in D
            D[k]=(slot,b)
    C['ordinaryConfigStreams']+=len(configs)
    refs={k:rooted(b,c,N) for k,(i,b) in rfs.items()}
    foot={}
    for k,(i,b) in configs.items():
        foot[k]=defaultdict(set)
        for a in pairs[h[:8],i]:
            assert len(b)>=a+8 and unpack_from('<I',b,a-4)[0]==1
            foot[k][b[a:a+8]].add(a)
    for k,(i,b) in configs.items():
        own,full,clock=refs.get(k,(set(),{},set()))
        sibling=set().union(*(v[0]for j,v in refs.items() if j!=k))
        siblingFull=set().union(*(v[1]for j,v in refs.items() if j!=k))
        siblingFoot=set().union(*(v for j,v in foot.items() if j!=k))
        local=defaultdict(set)
        for _,j,t,d,x,y in anchors(b,{v for v,_ in N}):
            if (x,y) in own:local[t,d].add((x,y))
        classes={p for p,v in local.items() if len(v)>=3 and len({x for x,_ in v})>=2}
        if mode=='original':X=W.pop((h,i),[])
        else:
            X=[]
            if classes:
                pattern=re.compile(b'|'.join(re.escape(t.to_bytes(2,'little')+d.to_bytes(2,'little')) for t,d in sorted(classes)))
                local_positions={x.start() for x in pattern.finditer(b) if (v:=link(b,x.start())) and v[1] in own}
                X=[(c,a+12,z,len(b)) for a,z in zip(sorted(local_positions),sorted(local_positions)[1:])if z-a-12 in (16,24)]
        for cc,a,z,n in X:
            assert cc==c and n==len(b)
            q0=link(b,a-12);q1=link(b,z)
            C['windows']+=1; C['bytes']+=z-a
            if not q0 or not q1:
                C['rejectedPhysicalFlank']+=1;continue
            if q0[1] not in own or q1[1] not in own:
                C['unrootedOwnRfFlank']+=1;continue
            if q0[0] not in classes or q1[0] not in classes:
                C['unrootedLocalClassPair']+=1;continue
            C['eligibleWindows']+=1;C['eligibleBytes']+=z-a
            by[c][z-a]+=1;files.add(h)
            C['windowsWithRfSibling']+=any(j!=k and refs[j][0] for j in refs)
            C['windowsWithTypedOwnFooters']+=bool(foot[k])
            C['windowsWithTypedSiblingFooters']+=bool(siblingFoot)
            flank={q0[1],q1[1]}
            for p0 in (a-12,z):
                for d0 in (-4,-2,2,4):
                    C['shiftedFlankTrials']+=1
                    r=link(b,p0+d0)
                    C['shiftedRootedFlanks']+=bool(r and r[0] in classes and r[1] in own)
            for length,role in [(8,'stampedPair'),(16,'fullNamingRow'),(8,'bodyFaceFooter')]:
                for p in range(a,z-length+1):
                    raw=b[p:p+length]
                    C[role+'Reads']+=1
                    if role=='bodyFaceFooter':
                        C['typedOwnFooterComparableReads']+=bool(foot[k])
                        C['typedSiblingFooterComparableReads']+=bool(siblingFoot)
                    if role=='stampedPair':
                        v=unpack_from('<II',raw)
                        same=v in own;other=v in sibling; contextual=v in flank
                        source=sorted(full.get(b[p-8:p+12],())) if p>=8 else []
                    elif role=='fullNamingRow':
                        same=raw in full;other=raw in siblingFull
                        contextual=unpack_from('<II',raw,8) in flank
                        source=sorted(full.get(raw,()))
                    else:
                        same=raw in foot[k];other=raw in siblingFoot;contextual=False
                        source=sorted(foot[k].get(raw,()))
                    C[role+'OwnMatches']+=same; C[role+'SiblingOnly']+=other and not same
                    if not same:continue
                    phase=[d for d in (-4,-2,2,4)if a<=p+d<=z-length and b[p+d:p+d+length]==raw]
                    C[role+'DisplacedMatches']+=len(phase)
                    C[role+'FlankKey']+=contextual
                    hits.append([h,i,c,k,a,z,p,role,contextual,other,phase,source,sha256(b).hexdigest()])
assert not W
print(json.dumps(dict(mode=mode,counts=C,saveWidths=by,files=len(files),hits=sorted(hits)),sort_keys=True,separators=(',',':')))
