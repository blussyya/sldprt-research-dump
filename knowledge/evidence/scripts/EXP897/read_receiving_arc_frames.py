"""Find validated sketch poses between a receiving array and the next feature."""
from pathlib import Path
from collections import defaultdict
import itertools,json,math,re,struct,sys
B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{x}')for x in (170,183,225,226)]
from arrays import arrays,inputs,u16,u32
from names import candidates,features_tag
from placements import pose,planes,REF
from face_poses import pose as face_pose,FACE
from references import tag
from virtual import recover

T=1e-12

def match(a,b):return math.dist(a,b)<=T
def rT(m):return tuple(m[j*3+i]for i in range(3)for j in range(3))
def mv(A,x):return tuple(sum(A[i*3+j]*x[j]for j in range(3))for i in range(3))
def face_valid(b,a):
    if b[a+48] not in (0,1):return None
    if struct.unpack_from('<d',b,a+49+72*b[a+48]+24)!=(1.,):return None
    origin,N,flag,M,w,q,end=face_pose(b,a)
    if not match(M[2::3],N) or not match(mv(rT(M),origin),tuple(-x for x in q)):return None
    return M,q

def scan(root,maps,table):
    R=defaultdict(list)
    for r in json.load(open(table))['rows']:
        if 'receiverArray'in r:R[r['file'],r['stream']].append(r)
    out=[]
    for f in inputs(Path(root),Path(maps)):
        for s in f['streams']:
            G=R.pop((f['sha'],s['id']),[])
            if not G:continue
            b=s['data'];code=f['version'];P={}
            lw=next((x for x in f['streams']if x['name']==s['name'].replace('-ResolvedFeatures','-LWDATA')),None)
            try:P=planes(lw,code) if lw else {}
            except (AssertionError,IndexError,ValueError,struct.error):pass
            F=list(candidates(b,features_tag(b)))
            A=list(arrays(b,code));B,_=recover(b,code,A)
            H={x[0]:x[1]for x in [*A,*(q for q,_,_ in B)]}
            standard=[]
            if P:
                p0=b.find(REF)
                if p0>=0:
                    p0+=len(REF)
                    try:
                        q,c=tag(b,p0,len(b));k=c[3]|0x8000
                        starts=[p0]+[x.start()for x in re.finditer(re.escape(struct.pack('<HI',k,2)),b)]
                        for a in sorted(set(starts)):
                            try:
                                q=(p0+2)if a==p0 else a+2
                                _,ident,stamp,kind,flag,M,t,x,z,word=pose(b,q,code)
                                O,N,M2,q2=P[ident]
                                if match(M,M2) and match(t,q2):standard.append((a,x,z,M,t,ident,flag))
                            except (AssertionError,IndexError,ValueError,struct.error,KeyError):continue
                    except (AssertionError,IndexError,ValueError,struct.error,KeyError):pass
            for a,G0 in itertools.groupby(sorted(G,key=lambda x:x['receiverArray']),key=lambda x:x['receiverArray']):
                G1=list(G0)
                z=H[a]
                upper=next((p for p,_,_,_ in F if p>=z), min(len(b),z+7000))
                high=min(upper,len(b)-200)
                Q=[]
                for start,x,end,M,t,ident,flag in standard:
                    if z<=start<upper and end<=upper:Q.append((start,x,M,t,'LWDATA',ident,flag))
                for p in range(z,high):
                    if b[p+48]not in (0,1):continue
                    if b[p+49+72*b[p+48]+30:p+49+72*b[p+48]+32]!=bytes.fromhex('f03f'):continue
                    try:
                        q=face_valid(b,p)
                    except (AssertionError,IndexError,ValueError,struct.error):continue
                    if q:
                        M,t=q;Q.append((p-2,p+49+72*b[p+48],M,t,'literalFacePlane'if b[p-len(FACE):p]==FACE else 'facePoseLayout',None,b[p+48]))
                by=defaultdict(list)
                for p,x,M,t,kind,plane,flag in Q:by[M,t].append([p,x,kind,plane,flag])
                out.append(dict(file=f['sha'],stream=s['id'],code=code,array=a,arrayEnd=z,nextNode=upper,arcOffsets=[x['arc']for x in G1],
                    poseGroups=list(by.values())))
    assert not R
    return sorted(out,key=lambda q:(q['file'],q['stream'],q['array']))

if __name__=='__main__':
    print(json.dumps(scan(*sys.argv[1:]),indent=2))
