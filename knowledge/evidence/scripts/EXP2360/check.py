import base64,gzip,json,lzma,re,struct,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path

S,R=map(Path,sys.argv[1:3]);mode=sys.argv[3]
load=lambda p:json.loads(p.read_bytes())
xz=lambda p:json.loads(lzma.decompress(p.read_bytes()))
rank=R.read_bytes()
assert sha256(rank).hexdigest()==load(S/'EXP2351/ledger.json')['rankSHA256']
L,T='feature.tail','parameterLeadIn.prefixWordsUnknown'
W=[r for r in json.loads(rank)['rows'] if r[5:7]==[L,T] and r[8]=='Config-N-ResolvedFeatures']
assert len(W)==42 and sum(r[4]-r[3] for r in W)==24378
if mode=='scope':
    print(json.dumps(dict(rows=W)));sys.exit()
sys.path[:0]=[str(S/f'EXP{x}') for x in (1238,203)]
from check_display_to_legacy import layouts,history_versions
from feature_nodes import body,candidates,features_tag,clock
O=set(xz(S/'EXP186/atlas.json.xz'))
D=(-4,-2,2,4)
F=bytes.fromhex('00000000ffffffff000000000000')
short=lambda n:0x8000<n<65535
I={(h,i,p):(z,u,v,t,e,k) for h,i,p,z,u,v,t,e,k,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz'))}
P={(h,i,a):tuple(row) for h,i,c,a,*row in xz(S/f'EXP1179/{mode}-parameter-lead-ins.json.xz')['rows']}
G=defaultdict(list)
for h,i,c,a,z,l,t,size,k in W:G[h[:8],i].append((c,a,z,size,None))
if mode=='net':
    G.clear()
    for r in xz(S/'EXP1238/legacy-display-net.json.xz')['rows']:
        if r['code'] in {q[2] for q in W}:
            G[r['file'],r['stream']].append((r['code'],None,r['z'],None,r))
old=defaultdict(list)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,z,*_ in load(S/f'EXP{n}/proposal.json'):old[h[:8],i].append((a,z))
for n,f,k in ((2181,'delta-and-ledger','delta'),(2283,'ledger','extractedDelta'),
              (2289,'ledger','extractedDelta'),(2297,'ledger','extractedDelta'),(2317,'ledger','extractedDelta'),
              (2329,'ledger','extractedDelta'),(2345,'ledger','extractedDelta'),(2351,'ledger','extractedDelta')):
    for h,i,j,ww in load(S/f'EXP{n}/{f}.json')[k]:
        assert j is None
        old[h[:8],i].extend((a,z) for a,z,*_ in ww)
ERR=(AssertionError,UnicodeError,ValueError,IndexError,struct.error)
counts=Counter();out=[];netFiles=set();widths={z-a for _,_,_,a,z,*_ in W}
def nodes(b,h,i,c):
    try: Q=list(candidates(b,features_tag(b)))
    except ERR:return {}
    N=defaultdict(list)
    for j,(p,e,k,name) in enumerate(Q):
        stop=Q[j+1][0] if j+1<len(Q) else len(b)
        try:r,_=body(b,e,stop,c)
        except ERR:continue
        if not r:continue
        if mode=='original' and (e,*r[:4],k)!=I.get((h,i,p)):continue
        N[r[3]+(12 if c>=10000 else 4)].append((p,r[3],r[2]+46,k,name))
    return N

def rawright(b,z):
    if z<0 or z+22>len(b) or b[z:z+14]!=F:return
    o,u,v=struct.unpack_from('<HIH',b,z+14)
    return (o,u,v) if short(o) and short(v) and u in (1,2) else None

for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    want=[key for key in G if key[0]==h[:8]]
    if not want:continue
    H=[]
    for i,n,v in ss:
        if n.split('/')[-1]=='History':H.append(base64.b64decode(v,validate=True))
    if len(H)!=1:
        counts['unavailableUniqueHistory']+=sum(len(G.pop(key)) for key in want)
        continue
    releases={x for x in history_versions(H[0]) if 0<x<=c}
    streams=[]
    for i,n,data in ss:
        m=re.fullmatch(r'(?:Contents/)?Config-([0-9]+)-ResolvedFeatures',n,re.I)
        if not m:continue
        b=base64.b64decode(data,validate=True)
        streams.append((i,int(m[1]),b,nodes(b,h,i,c)))
    for i,cfg,b,N in streams:
        J=G.pop((h[:8],i),[])
        for code,a,z,size,prior in J:
            counts['scope']+=1
            assert code==c and (size is None or size==len(b))
            val=rawright(b,z);rr=P.get((h[:8],i,z+22))
            if not val or not rr or val!=rr[:3]:
                counts['namedParameterLeadInRefused']+=1
                continue
            if mode=='net':
                witness=layouts(b,prior['gapStart'],z,c,releases)
                if len(witness)!=1 or (witness[0][0],witness[0][1],witness[0][5])!=(prior['a'],prior['p'],prior['release']):
                    counts['netHistoricalLayoutRefused']+=1
                    continue
                netFiles.add(h)
                counts['netHistoricalLayout']+=1
                counts['netHistoricalOlder']+=witness[0][5]<c
                counts['netWithParsedFeature']+=bool(N)
                a=[z-k for k in widths if z-k in N]
                if len(a)!=1:
                    counts['netAmbiguousFeatureTail' if a else 'netNoFeatureTailAtAnyTestedWidth']+=1
                    continue
                a=a[0]
            previous=N.get(a,[])
            if len(previous)!=1:
                counts['leftFeatureRefused']+=1
                continue
            p,end,clockAt,k,name=previous[0]
            args=layouts(b,a,z,c,releases)
            if len(args)!=1:
                counts['legacyBlockRefused']+=1
                continue
            x,empty,first,neg,mark,release,flag,tail=args[0]
            if prior is not None:assert (x,empty,release)==(prior['a'],prior['p'],prior['release'])
            sh=[(a+d in N, bool(rawright(b,z+d)), bool(layouts(b,a,z+d,c,releases)),
                 int.from_bytes(b[x+d:x+d+4],'little') in releases) for d in D]
            if any(any(row) for row in sh):
                counts['shiftRefused']+=1;continue
            if any(x<t and q<x+4 for q,t in old[h[:8],i]):
                counts['sparseOverlap']+=1;continue
            counts['guarded']+=1
            counts['older']+=release<c
            f=b[clockAt:clockAt+8]
            assert len(f)==8
            nontrivial=700000000<=clock(b,clockAt)<=2200000000
            ownClock=nontrivial and b.find(f,a,z)>=0
            ownSwapped=nontrivial and b.find(f[4:]+f[:4],a,z)>=0
            counts['clockComparable']+=nontrivial
            counts['clockCopy']+=ownClock
            counts['swappedClockCopy']+=ownSwapped
            alternatives=[]
            for j,other,bb,NN in streams:
                if other==cfg:continue
                same=[(aa,row[2]) for aa,rs in NN.items() for row in rs if row[3:]==(k,name)]
                alternatives.append([j,other,len(same),sum(bb[q:q+8]==f for _,q in same)])
            out.append([h,i,c,cfg,a,z,x,release,sha256(b).hexdigest(),p,end,clockAt,sh,nontrivial,ownClock,ownSwapped,alternatives])
if mode=='original':assert not G and counts['scope']==42
else:
    counts['missingPriorScope']=sum(map(len,G.values()))
    counts['netHistoricalFiles']=len(netFiles)
print(json.dumps(dict(counts=counts,rows=sorted(out)),sort_keys=True,separators=(',',':')))
