import base64,gzip,json,lzma,re,struct,sys,zlib
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

S,R=map(Path,sys.argv[1:3]); mode=sys.argv[3]
rank=R.read_bytes()
assert sha256(rank).hexdigest()==json.loads((S/'EXP2297/ledger.json').read_bytes())['rankSHA256']
L='parameterDisplayTail.emptyCString'; T='feature.name'
W=[q for q in json.loads(rank)['rows'] if q[5:7]==[L,T] and q[8]=='Config-N-ResolvedFeatures']
assert len(W)==284 and sum(q[4]-q[3] for q in W)==45657
if mode=='scope':
    print(json.dumps(dict(rows=W)))
    sys.exit()
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
sys.path.insert(0,str(S/'EXP203'))
from feature_nodes import candidates,features_tag,body,xml
exec(compile(Path(__file__).with_name('keywords.inc').read_text(),'keywords.inc','exec'))
ERR=(AssertionError,ValueError,UnicodeError,IndexError,struct.error,ET.ParseError,zlib.error)
I={(h,i,a):(z,e,k) for h,i,a,z,_,_,_,e,k,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz'))}
G=defaultdict(list)
for h,i,c,a,z,*_ in W:
    G[h,i].append((a,z,None,c))
if mode=='net':
    raw=(S/'EXP2259/net.json').read_bytes()
    assert sha256(raw).hexdigest()=='7d08e9f51f5717b3c3f15c68a68e1a959660ef3259056ce4ffdd3b60cca41e29'
    G.clear()
    sample=json.loads(raw)['rows']
    assert len(sample)==50 and len({x['h'] for x in sample})==36
    for q in sample:G[q['h'],q['i']].append((q['a'],q['z'],q['digest'],q['c']))
U=lambda b,p:struct.unpack_from('<H',b,p)[0]
short=lambda t:0x8000<=t<0xffff
counts=Counter()
observations=[]
A=defaultdict(list)
CF={}
for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    K=defaultdict(set)
    for i,n,v in ss:
        if n.rsplit('/',1)[-1].lower() not in ('keywords','keywords__zlb'):continue
        try:
            for k,x in keyword_pairs(base64.b64decode(v,validate=True),n):
                if x!='swfeature' and x!='feature':K[k].add(x)
        except ERR:continue
    for i,n,raw in ss:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        if not m:continue
        CF[h,i]=int(m[1])
        windows=G.pop((h,i),[])
        if not windows:continue
        b=base64.b64decode(raw,validate=True)
        streams=Counter()
        try:
            cand=list(candidates(b,features_tag(b)))
        except ERR:
            cand=[]
        F={}
        for p,z,k,name in cand:
            if p<4:continue
            ky=K[k,name]
            if len(ky)!=1:continue
            try:
                r,_=body(b,z,len(b),c)
            except ERR:continue
            if r:
                kind,=ky
                F[p]=(z,r[-2],k,kind)
                for d in (-4,-2,0,2,4):
                    if p+d>=2:
                        tag=U(b,p+d-2)
                        if short(tag):A[h,i,d,tag].append((p,kind))
        for a,z,dg,code in windows:
            assert c==code and (dg is None or dg==sha256(b).hexdigest())
            counts['windows']+=1
            if z not in F or b[a-4:a]!=bytes.fromhex('fffeff00'):
                counts['typedRightRefused']+=1
                continue
            z1,e,k,t=F[z]
            if mode=='original' and (z1,e,k)!=I.get((h,i,z)):
                counts['indexedRightRefused']+=1
                continue
            counts['typedRight']+=1
            observations.append((h,i,c,a,z,t,[U(b,z+d-2) for d in (-4,-2,0,2,4)]))
assert not G
stat=[]
for h,i,c,a,z,t,tags in observations:
    modes=[]
    for tag,d in zip(tags,(-4,-2,0,2,4)):
        same=[k for p,k in A.get((h,i,d,tag),[]) if p<a]
        other=[k for (f,j,o,u),r in A.items() if (f,o,u)==(h,d,tag) and CF[h,j]!=CF[h,i] for _,k in r]
        modes.append([len(same),same.count(t),len(set(same)),len(other),other.count(t),len(set(other))])
    same=A.get((h,i,0,tags[2]),[])
    sameGood=min((p for p,k in same if p<a and k==t),default=None)
    sameWrong=min((p for p,k in same if p<a and k!=t),default=None)
    stat.append([h,i,c,a,z,short(tags[2]),modes,[sameGood,sameWrong]])
print(json.dumps(dict(counts=counts,rows=sorted(stat)),sort_keys=True,separators=(',',':')))
