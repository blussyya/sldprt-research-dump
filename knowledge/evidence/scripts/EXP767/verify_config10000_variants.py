from collections import Counter,defaultdict
from pathlib import Path
import json,math,struct,sys
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (179,183,234,237)]
from arrays import inputs
from config import second,walk
from views import VIEW,read as model_views
from annotation_views import A,group,trailer

W={}
for path in sys.argv[3:]:
    for r in json.load(open(path))['rows']:
        if r[6] is not None or r[27] is None or r[3]!=r[5]:
            continue
        key=r[0],r[1]
        assert key not in W
        W[key]=r
C=defaultdict(Counter)
out=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d=f['sha'][:8]
    if not any(k[0]==d for k in W):continue
    streams={s['name']:s for s in f['streams']}
    for name,s in streams.items():
        if (d,name) not in W:continue
        r=W.pop((d,name))
        rf=streams[name+'-ResolvedFeatures']
        code=int(f['version'])
        C[code]['archives']+=1
        b=s['data']
        assert r[2]==code and r[6] is None
        rf_first=struct.unpack_from('<I',rf['data'],0)[0]
        assert r[3]==rf_first==r[5] and len(b)==r[4]
        C[code]['exactPayloadEnd']+=1
        C[code]['sameFirstFeatureIndex']+=1
        _,before,count,v,n,at,nxt=r[22]
        pos=second(b,struct.unpack_from('<I',b,14)[0])
        spans=[]
        g=walk(b,pos,code,spans,d,s['id'])
        atoms=[a for a in spans if a[2]=='atom']
        ghosts=[a for a in spans if a[2]=='ghost']
        assert pos==before and count==len(atoms) and len(ghosts)==n==len(g)
        assert max(p[1] for p in spans)==at
        C[code]['atoms']+=count
        C[code]['ghosts']+=n
        model=list(model_views(b,b.index(VIEW),code))
        assert len(model)==10
        rsteps=r[21]
        assert [(v[0],v[4]) for v in model]==[(a,z) for a,z,_next,cl,_ in rsteps if cl=='moView_c']
        C[code]['standardModelViews']+=10
        l,a,count,p,z,high,rows=r[24]
        assert b.startswith(A,a)
        independent,end=group(b,a,code,count,30 if code==9000 else 32)
        assert end==p and [(x[0],x[5],x[-1]) for x in independent]==[(x[1],x[2],x[3]) for x in rows]
        form,last,high0=trailer(b,end,code,max(q[-1] for q in independent),count)
        assert form=='standard' and last<=z and high0==high
        C[code]['countedAnnotationViews']+=count
        plane=r[29]
        if plane is not None:
            tag,word=struct.unpack_from('<HI',b,plane)
            assert tag==0x80bf and word>4096
            assert all(math.isfinite(struct.unpack_from('<d',b,plane+j)[0]) for j in (-7,1,9))
        C[code]['rejectedPlaneClassCandidates']+=int(plane is not None)
        am,end,one,views=r[25]
        version=struct.unpack_from('<I',b,am)[0]
        assert (version,one) in ((4,1),(57,None))
        C[code][f'markVersion{version}']+=1
        slot=am+(54 if version==4 else 193)
        n0,n1,n2=struct.unpack_from('<3H',b,slot)
        roles=dict((j,t) for j,t,_ in r[-2])
        assert n0==0x8000|8 and n1==1 and roles[n2&0x7fff]=='moAnnotationView_c'
        assert slot<end==r[27][0] and r[27][2]==len(b) and r[27][-1]==195
        C[code]['markAnnotationViews']+=1
        out.append([d,s['id'],rf['id'],code,len(b),rf_first,r[22],r[23],r[24],r[25],r[27]])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(out)),indent=2,sort_keys=True))
