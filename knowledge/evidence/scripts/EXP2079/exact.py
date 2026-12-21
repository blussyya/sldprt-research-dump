from bisect import bisect_right
from collections import Counter
from fractions import Fraction as F
from functools import cache
from hashlib import sha256
from pathlib import Path
import json,lzma,struct,sys
from math import inf,isfinite,nextafter

S=Path(sys.argv[1])
def load(p):return json.load(open(p))
E=lzma.decompress((S/'EXP2029/residual.ndjson.xz').read_bytes())
assert sha256(E).hexdigest()==load(S/'EXP2029/counts.json')['residualSHA256']
L={(h,i,f):{p for a,z,c,_ in rr if c=='INTERSECTION_DATA.values' for p in range(a,z)}for h,i,f,rr in map(json.loads,E.splitlines())}
ref={}
for r in json.load(lzma.open(S/'EXP1689/proof.json.xz'))['frames']:
 for c in r['records']:
  if r['h'].startswith('db8a97e2') and r['frame']==0 and c['curve'] in (176,184,191,198):
   ref[r['h'],r['stream'],r['frame'],c['curve']]=(r,c)
assert len(ref)==4
ctx={}
file=S/'EXP2049/check-cells.py'
exec(compile(file.read_text().split('items=json.load(sys.stdin)',1)[0],str(file),'exec'),ctx)
deboor=ctx['deboor'];basis=ctx['bs_basis']

def unpack_binary(span):
 b=bytes.fromhex(span[2]); assert len(b)==span[1]-span[0] and not len(b)%8
 return tuple(q for q, in struct.iter_unpack('>d',b))

def dec(v):
 assert isfinite(v) and v!=-3.14158e13
 return F(v)

def words(span):return tuple(map(dec,unpack_binary(span)))

def axis(a):
 d,n,z=a['degree'],a['n'],a['nKnots'];K=words(a['knots']); M=a['mult']
 assert len(K)==len(M)>=z and set(K[z:])<={0} and not any(M[z:])
 assert K[:z]==tuple(sorted(set(K[:z]))) and all(0<m<=d+1 for m in M[:z])
 U=tuple(k for k,m in zip(K[:z],M[:z]) for _ in range(m))
 assert 0<d<n and len(U)==n+d+1
 return U,d,n,words(a['original']),words(a['extended'])

def surface(r):
 A=[axis(x) for x in r['axes']]
 nu,nv=tuple(x[2] for x in A);dim=r['dim'];w=words(r['controls'])
 assert len(w)==nu*nv*dim and dim==(4 if r['rat'] else 3)
 C=tuple(w[j:j+dim] for j in range(0,len(w),dim))
 if dim==3:C=tuple((*p,F(1))for p in C)
 assert all(p[3]>0 for p in C)
 return A,C

def eligible(A,uv):
 for (K,d,n,P,E),x in zip(A,uv,strict=True):
  if not (len(P)==len(E)==2 and max(K[d],P[0],E[0])<=x<=min(K[n],P[1],E[1])):
   return False
 return True

def eval3(B,uv,checked=False):
 A,C=B
 if not eligible(A,uv):return None
 i,j=[min(n-1,max(d,bisect_right(K,x)-1))for (K,d,n,*_),x in zip(A,uv,strict=True)]
 (U,p,nu,*_),(V,q,nv,*_)=A
 x,y=uv
 W=[C[k*nv+j-q:k*nv+j+1]for k in range(i-p,i+1)]
 a=deboor(U,p,i,x,[deboor(V,q,j,y,w)for w in W])
 if checked:
  u,_=basis(U,p,i,x);v,_=basis(V,q,j,y)
  assert a==tuple(sum(ui*vj*row[b][k] for ui,row in zip(u,W,strict=True) for b,vj in enumerate(v)) for k in range(4))
 assert a[-1]>0
 return tuple(w/a[-1]for w in a[:3])

@cache
def cell(x,negative):
 lo=(F(nextafter(x,-inf))+F(x))/2;hi=(F(nextafter(x,inf))+F(x))/2
 if x==0:return (lo,F(0)) if negative else (F(0),hi)
 return lo,hi

@cache
def slope_bounds(B,i,j):
 (U,p,nu,*_),(V,q,nv,*_)=B[0]
 C=B[1]
 G=[C[k*nv+j-q:k*nv+j+1]for k in range(i-p,i+1)]
 WW=[a[-1]for r in G for a in r]
 lo=min(WW)
 hi=[max(abs(a[k]/a[3])for r in G for a in r)for k in range(3)]
 def mx(rows):
  return tuple(max(abs(z[k])for z in rows)for k in range(4))
 Du=mx([tuple(p*(b-a)/(U[i-p+l+p+1]-U[i-p+l+1]) for a,b in zip(G[l][m],G[l+1][m],strict=True))
        for l in range(p)for m in range(q+1)])
 Dv=mx([tuple(q*(b-a)/(V[j-q+m+q+1]-V[j-q+m+1]) for a,b in zip(G[l][m],G[l][m+1],strict=True))
        for l in range(p+1)for m in range(q)])
 return tuple(tuple((D[k]+hi[k]*D[3])/lo for k in range(3)) for D in (Du,Dv))

def excluded(B,uv,cells,R,v):
 A=B[0]
 ix=[min(n-1,max(d,bisect_right(K,x)-1))for (K,d,n,*_),x in zip(A,uv,strict=True)]
 if not all(len(O)==len(E)==2 and max(K[i],O[0],E[0])<=a<=b<=min(K[i+1],O[1],E[1])
        for (K,d,n,O,E),i,(a,b) in zip(A,ix,cells,strict=True)):
  return False
 span=[max(x-a,b-x)for (a,b),x in zip(cells,uv,strict=True)]
 D=slope_bounds((tuple(A),B[1]),*ix)
 err=[sum(r[k]*t for r,t in zip(D,span,strict=True))for k in range(3)]
 return any(x+e<a or x-e>b for x,e,(a,b) in zip(v,err,R,strict=True))

def result(v, xyz, R):
 if v is None:return 'domainRefused'
 if v==xyz:return 'literalExact'
 if all(lo<q<hi for q,(lo,hi) in zip(v,R,strict=True)):return 'strictXYZCell'
 return 'centralValueMiss'

out=[]
for f in json.load(sys.stdin):
 key=tuple(f[k]for k in ('h','stream','frame'))
 C={r['surface']:surface(r) for r in f.get('rows',[])}
 for r in f.get('rows',[]):
  ref0,c=ref.pop((*key,r['curve']))
  assert c['uvType']==4 and c['extraTupleCount']==0 and f['expandedDigest']==ref0['expandedDigest'] and f['streamDigest']==ref0['streamDigest']
  assert (r['support'],r['chart'],r['id'],r['count'],r['data'][:2],r['xyz'][:2]) == (c['surfaceOrder'],c['chart'],c['data'],c['sampleCount'],c['dataRange'],c['positionRange'])
  B=C[r['surface']]
  W=C[next(k for k in C if k!=r['surface'])]
  H=bytes.fromhex(r['data'][2]); P0=bytes.fromhex(r['xyz'][2])
  rows=[];R0=Counter()
  lo2=hi2=None
  ends=[]
  for k,(i,label,span) in enumerate(r['limits']):
   assert label=='L'
   a=bytes.fromhex(span[2]); assert len(a)==24
   hits=[j for j in range(r['count'])if P0[24*j:24*j+24]==a]
   assert any(row==[k,i,label,0,hits] for row in c['limitWitnesses'])
   ends.append([i,hits])
  u=next(j for j,(_,t) in enumerate(r['support'])if t=='B_SURFACE')
  for j,(ds,xs) in enumerate(zip(struct.iter_unpack('>4d',H),struct.iter_unpack('>3d',P0),strict=True)):
   uv=tuple(map(dec,ds[2*u:2*u+2]));xyz=tuple(map(dec,xs))
   R=tuple(cell(x,bool(P0[24*j+8*k]&0x80))for k,x in enumerate(xs))
   a=r['data'][0]+32*j+16*u
   value=eval3(B,uv,j in (0,1,r['count']-1))
   b=result(value,xyz,R)
   if value is not None:
      d2=sum((a-b)**2 for a,b in zip(value,xyz,strict=True))
      lo2=d2 if lo2 is None else min(lo2,d2)
      hi2=d2 if hi2 is None else max(hi2,d2)
   if b=='centralValueMiss':
      uvCells=tuple(cell(v,bool(H[32*j+8*(2*u+k)]&0x80))for k,v in enumerate(ds[2*u:2*u+2]))
      if excluded(B,uv,uvCells,R,value):b='strictBoxExcluded'
   cc={
      'swap':result(eval3(B,uv[::-1]),xyz,R),
      'wrongSpline':result(eval3(W,uv),xyz,R),
      'wrongSupportWords':result(eval3(B,tuple(map(dec,ds[2*(1-u):2*(1-u)+2]))),xyz,R),
   }
   coarse=[all(x in L[key]for x in range(a+8*k,a+8*k+8))for k in (0,1)]
   R0[b]+=1
   rows.append([j,a,coarse,b,cc])
  def bin2(v):
   if not v:return None
   k=v.numerator.bit_length()-v.denominator.bit_length()
   k-=v<F(2)**k
   assert F(2)**k<=v<F(2)**(k+1)
   return [k,k+1]
  out.append(dict(h=key[0],stream=key[1],frame=key[2],source=f['expandedDigest'],streamHash=f['streamDigest'],
                  curve=r['curve'],support=r['support'],splineSlot=u,data=r['id'],chart=r['chart'],face=r['face'],surface=r['surface'],
                  squaredMismatchBins=[bin2(lo2),bin2(hi2)],typedLimitEchoes=ends,
                  limits=[(i,k,span[:2])for i,k,span in r['limits']], counts=R0, rows=rows))
assert not ref
print(json.dumps(out,sort_keys=True,separators=(',',':')))
