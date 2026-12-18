from pathlib import Path
import json,sys,math,re,struct
P=Path(__file__).resolve().parent.parent;sys.path[:0]=[str(P/f'EXP{i}') for i in (183,192,195)]
from parameters import candidates,features_tag,inputs,short
from arrays import arrays,u16
from virtual import recover
J=json.load(open(P/'EXP876'/'original.json'))['rows'];A=sorted([q for q in J if q['file'].startswith('e8c40c25')],key=lambda q:q['start'])
h=A[0]['file'];f,=[x for x in inputs(Path(sys.argv[1]),Path(sys.argv[2])) if x['sha']==h];s=f['streams'][8];b=s['data'];c=f['version'];assert c==12000
K=list(arrays(b,c));V,_=recover(b,c,K);Q=K+[r[0]for r in V];row,=[q for q in Q if q[0]==A[0]['sketch']]
_,_,ps,ls,arcs,_=row
XY=[struct.unpack_from('<2d',b,r[3]+2)for r in ps];L=[struct.unpack_from('<2H',b,r[3])for r in ls];A0=[(u16(b,r[2]),*struct.unpack_from('<2H',b,r[3]))for r in arcs]
S=[]
for q in A:
 h=[r[1]for r in q['handles']];rec=[]
 for j in h[2:4]:rec.append(['line',*[XY[x]for x in L[j]],[],None,None])
 for j in h[4:6]:
  center,u,v=A0[j];at=arcs[j][3]+16;sign,=struct.unpack_from('<i',b,at);assert sign in (-1,1)
  rec.append(['circle',XY[u],XY[v],XY[center],sign,at])
 S.append([q['precedingWord'],q['start'],rec,XY[h[1]]])
D=list(candidates(b,features_tag(b)))
k=next(j for j,q in enumerate(D)if q[2]==101)
assert D[k-1:k+2]==[(84008,84050,100,'Cut-Extrude3'),(87229,87261,101,'Sketch6'),(151811,151853,146,'Cut-Extrude4')]
F=[]
for hit in re.finditer(re.escape(struct.pack('<d',1.0)),b[D[k][0]:D[k+1][0]]):
 p=D[k][0]+hit.start()-96
 if p<D[k][0]:continue
 R=struct.unpack_from('<9d',b,p);T=struct.unpack_from('<3d',b,p+72)
 if any(not math.isfinite(v) or abs(v)>1+1e-12 for v in R)or not all(math.isfinite(v) and abs(v)<2 for v in T):continue
 rows=[R[j:j+3]for j in (0,3,6)]
 assert len(rows)==3
 dot=lambda a,b:sum(x*y for x,y in zip(a,b))
 if any(abs(dot(rows[i],rows[j])-(i==j))>1e-12 for i in range(3)for j in range(3)):continue
 F.append([p,R,T])
assert [q[0]for q in F]==[150915,151568,151676]
N=[(p,a,n,struct.unpack_from('<d',b,a)[0])for p,_,a,n in short(b,features_tag(b),c)if 84008<=p<87229]
assert N==[(85665,85697,'D1',0.0025)]
print(json.dumps(dict(file=f['sha'],stream=8,priorOwner=100,owner=146,sketch=101,frames=F,slots=S,
                      priorDepthAt=85697,priorDepth=0.0025)))
