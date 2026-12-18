"""Compare the stored arc sign with the outward side of each slot cap."""
from collections import Counter,defaultdict
from pathlib import Path
import json,math,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{i}')for i in (183,192)]
from arrays import inputs,arrays,u16
from virtual import recover

J=json.load(open(sys.argv[3]))['rows'];K=defaultdict(list)
for q in J:
 assert q['match']
 K[q['file'],q['stream']].append(q)
rows=[];stats=Counter();T=1e-9
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 D=f['sha'];c=f['version']
 if not any(d==D for d,i in K):continue
 for s in f['streams']:
  b=s['data'];i=s['id'];Qs=K.get((D,i),[])
  if not Qs:continue
  A=list(arrays(b,c));extra,_=recover(b,c,A);A={q[0]:q for q in A+[r[0]for r in extra]}
  for h in Qs:
   _,_,points,lines,arcs,_=A[h['sketch']]
   XY=[struct.unpack_from('<2d',b,q[3]+2)for q in points]
   visits=[arcs[q[1]]for q in h['handles'][4:]]
   x,y=[XY[u16(b,q[2])]for q in visits]
   V=[v-u for u,v in zip(x,y)];L=math.hypot(*V);assert L>T
   U=[v/L for v in V]
   seq=[]
   for j,(a,arc) in enumerate(zip((x,y),visits)):
    p=arc[3]+16
    sign,=struct.unpack_from('<i',b,p);assert sign in (-1,1)
    e0,e1=struct.unpack_from('<2H',b,arc[3]);v=XY[e0];w=XY[e1]
    radius=math.dist(v,a)
    u0,u1=[x-y for x,y in zip(v,a)]
    predicted=(a[0]-sign*u1,a[1]+sign*u0)
    expected=tuple(k+d*radius*(2*j-1)for k,d in zip(a,U))
    wrong=(a[0]+sign*u1,a[1]-sign*u0)
    e=math.dist(predicted,expected);control=math.dist(wrong,expected)
    assert e<T and control>T and abs(math.dist(w,a)-radius)<T
    seq.append(dict(arc=h['handles'][j+4][1],signAt=p,sign=sign,midpointError=e,oppositeError=control))
    stats['counterclockwise' if sign==1 else 'clockwise']+=1
    stats['wrongSignRejected']+=control>T
   rows.append(dict(file=D,stream=i,version=c,sketch=h['sketch'],slotAt=h['start'],caps=seq))
assert len(rows)==len(J)
print(json.dumps(dict(counts=stats,rows=sorted(rows,key=lambda q:(q['file'],q['stream'],q['slotAt']))),sort_keys=True))
