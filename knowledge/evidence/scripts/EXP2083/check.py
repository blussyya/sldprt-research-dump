"""Read the six-item historical GUID variant withheld by the short-list reader."""
from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,lzma,re,struct,sys

S,D,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
original=mode=='original'
sys.path.insert(0,str(S/'EXP203'))
from feature_nodes import clock
N=struct.Struct('<4H2I')
DK=bytes.fromhex('7dc39425ad49b254')*2+bytes(2)
GUID=re.compile(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}')
NONE=bytes.fromhex('ffffffff00000000')
E=defaultdict(list)
E1160=defaultdict(list)
W=defaultdict(list)
if original:
    for r in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
        E[r[0],r[1]].append(r)
    for r in json.loads((D/'scope2.json').read_bytes())['rows']:
        if r[4]-r[3]==116:W[r[0],r[1]].append(r)
    assert sum(map(len,W.values()))==4
    for h,i,p,t,w,_,owners in json.loads(lzma.decompress((S/'EXP1160/original-copied-native-words.json.xz').read_bytes())):
        if owners:E1160[h,i].append((p,t,w))

def prefix(b,a):
    if a<40 or b[a-18:a]!=DK:return False
    t,u,v,n,f=struct.unpack_from('<H4I',b,a-40)
    return 0x8000<=t<65535 and (u,v) in ((1,0),(0xffffffff,0xffffffff)) and n==6 and f==0x200

def fence(b,z):
    return b[z:z+4]==bytes.fromhex('fffeff24') and bool(GUID.fullmatch(b[z+4:z+76].decode('utf-16le',errors='replace')))

def name(b,a):
    if a<0 or a+16>len(b):return None
    t,ctx,klass,doc,fid,sec=N.unpack_from(b,a)
    if 0x8000<=t<65535 and ctx==0 and 0x8000<=klass<65535 and 0<doc<32767 and fid and 700_000_000<=sec<=2_000_000_000:
        return klass,doc,fid,sec

def frame(b,a,z):
    if z-a!=116 or not fence(b,z) or not prefix(b,a) or b[z-12:z]!=bytes(12):return
    root=name(b,a)
    if not root:return
    q=a+16;items=[];sentinel=[]
    for j in range(5):
        if b.startswith(NONE,q):
            sentinel.append((j,q))
            q+=8
        else:
            v=name(b,q)
            if not v or v[:2]!=root[:2]:return
            w=struct.unpack_from('<i',b,q+16)[0]
            if not 0<=w<=32767:return
            items.append((q,v[2],v[3],w))
            q+=20
    if len(items)==4 and len(sentinel)==1 and q==z-12:return root,items,sentinel[0]

C=Counter();out=[];seen=set();codes=Counter()
for l in sys.stdin:
    h,c,ss=json.loads(l)
    for i,n,d in ss:
        if original and (h,i) not in W:continue
        b=b64decode(d);seen.add(h);codes[c]+=1
        known=defaultdict(set)
        for r in E[h,i]:
            assert len(b)>=r[6]+54
            known[r[8]].add(clock(b,r[6]+46))
        if original:
            candidates=[(r[3],r[4])for r in W.pop((h,i))]
        else:
            candidates=[(m.end(),m.end()+116) for m in re.finditer(re.escape(DK),b) if prefix(b,m.end()) and fence(b,m.end()+116)]
        for a,z in candidates:
            C['scopedWindows']+=1
            f=frame(b,a,z)
            if f is None:continue
            root,items,sentinel=f
            C['completeFrames']+=1
            C['shiftedFrameMatches']+=sum(frame(b,a+d,z+d) is not None for d in (-4,-2,2,4))
            refs=[(a,*root[2:])]+[t[:3]for t in items]
            C['namedFrames']+=len(refs)
            label=[s0 in known[fid] for _,fid,s0 in refs]
            C['archiveExactFeatureSecond']+=sum(label)
            C['archiveKnownFeature']+=sum(bool(known[fid])for _,fid,s0 in refs)
            C['archiveIdPlusOne']+=sum(s0 in known[fid+1] for _,fid,s0 in refs)
            C['archiveSecondPlusOne']+=sum(s0+1 in known[fid] for _,fid,s0 in refs)
            peers=[]
            index=E1160[h[:8],i]
            for j,(p,_,_) in enumerate(refs):
                same=[(k,t,w) for k,t,w in index if b[k-8:k]==b[p+8:p+16]]
                full=[(k,t,w) for k,t,w in same if b[k-16:k]==b[p:p+16]]
                local=[(k,t,w) for k,t,w in same if b[k-12:k]==b[p+4:p+16]]
                full_leaf=[(k,t)for k,t,w in full if j>0 and w==1 and b[k:k+4]==b[p+16:p+20]]
                C['independentSameFeatureSecondPlacements']+=bool(same)
                C['independentSameDocAndFeatureSecondPlacements']+=bool(local)
                C['independentFullNamePlacements']+=bool(full)
                C['independentFullNameAndOneWordPlacements']+=bool(full_leaf)
                peers.append([len(same),len(local),len(full),len(full_leaf)])
            out.append(dict(h=h,c=c,i=i,cfg=int(n.rsplit('-',2)[1]),a=a,z=z,
                 rfDigest=sha256(b).hexdigest(),frameDigest=sha256(b[a:z]).hexdigest(),refs=[t[0]for t in refs],independentNames=peers,
                 archivePair=label,sentinel=sentinel,leafOffsets=[r[0]+16 for r in items]))
assert not W
print(json.dumps(dict(counts=dict(C),codes=dict(codes),files=len(seen),rows=sorted(out,key=lambda r:(r['h'],r['i'],r['a']))),separators=(',',':'),sort_keys=True))
