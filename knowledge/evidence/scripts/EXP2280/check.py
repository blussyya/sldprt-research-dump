"""Check the independently verified modern parameter lead-in after a naming link."""
import base64,json,lzma,re,struct,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path

S,rank,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
K=['copiedNamingLink.savedSecond','longParameterBlock.firstMarkerUnknown']
R=[r for r in json.loads(rank.read_bytes())['rows'] if r[5:7]==K and r[-1]=='Config-N-ResolvedFeatures']
assert len(R)==57 and sum(r[4]-r[3] for r in R)==28817
known=defaultdict(list)
for h,i,j,rr in json.loads((S/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
    assert j is None
    known[h,i].extend((a,z) for a,z,*_ in rr)
for exp in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,z,*_ in json.loads((S/f'EXP{exp}'/'proposal.json').read_bytes()):
        known[h,i].append((a,z))
assert all(z<=p or q<=a for h,i,c,a,z,*_ in R for p,q in known[h,i])
if mode=='scope':
    print(json.dumps(dict(rows=sorted({(x[0],x[1]) for x in R})),separators=(',',':')))
    raise SystemExit
sys.path[:0]=[str(S/'EXP268'),str(S/'EXP1243')]
from topology_naming_rows import naming
from check_display_before_modern_parameter import choices,PAIR,history_versions
W=defaultdict(list)
for h,i,c,a,z,_,_,n,_ in R: W[h,i].append((c,a,z,n))
widths={z-a for v in W.values() for c,a,z,n in v}
if mode=='net':W.clear()
N={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
C=Counter();out=[]; seen=set()
def link(b,a):
    if a<16:return False
    x=naming(b,a-16)
    return bool(x and 0<x[2]<100000 and 700000000<=x[3]<=2200000000)
for h,c,rs in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    assert h not in seen and (mode!='net' or h in N)
    seen.add(h)
    history=[base64.b64decode(b,validate=True) for i,n,b in rs if n.rsplit('/',1)[-1].lower()=='history']
    codes=set().union(*(history_versions(x) for x in history))
    for i,n,v in rs:
        if not n.endswith('-ResolvedFeatures'):continue
        b=base64.b64decode(v,validate=True)
        scope=W.pop((h,i),[])
        if mode=='net' and c>=15000:
            for m in re.finditer(re.escape(PAIR),b):
                z=m.start()
                # Apply the full right frame before looking for a width-selected left.
                if not choices(b,0,z,c,range(1,25001)):continue
                good=[z-w for w in widths if link(b,z-w)]
                C['netAmbiguousLeftWidths']+=len(good)>1
                if len(good)==1:scope.append((c,good[0],z,len(b)))
        for cc,a,z,L in scope:
            assert cc==c and L==len(b)
            C['windows']+=1
            if not link(b,a):
                C['leftRefused']+=1; continue
            C['leftChecked']+=1
            if b[z:z+len(PAIR)]!=PAIR:
                C['rightMarkerRefused']+=1; continue
            C['rightMarkerChecked']+=1
            X=choices(b,a,z,c,range(1,25001))
            if len(X)!=1:
                C['noUniquePhysicalShape']+=1; continue
            m,=X
            u=m['releaseAt']; k=m['release']
            same=k in codes
            shift=sum(bool(choices(b,a,z+x,c,range(1,25001))) for x in (-4,-2,2,4))
            rawshift=sum(struct.unpack_from('<I',b,u+x)[0] in codes for x in (-4,-2,2,4))
            C['physicalShape']+=1
            C['exactTypedHistoryRelease']+=same
            C['exactCurrentSaveRelease']+=same and k==c
            C['onlyOlderHistoryRelease']+=same and k<c
            C['shiftedShape']+=shift
            C['shiftedHistoryWord']+=rawshift
            assert a<=m['start']<=u<u+4<=z
            if mode=='original':assert all(u+4<=p or q<=u for p,q in known[h,i])
            out.append([h,i,c,a,z,u,m['first'],same,k==c,shift,rawshift,sha256(b).hexdigest()])
assert not W
print(json.dumps(dict(mode=mode,counts=dict(C),rows=sorted(out)),sort_keys=True,separators=(',',':')))
