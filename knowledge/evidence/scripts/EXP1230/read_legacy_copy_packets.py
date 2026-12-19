"""Read the repeated geometry blocks and packed lists in a legacy copied link."""
from collections import Counter
from pathlib import Path
import json
import re
import struct
import sys

S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S/f"EXP{n}") for n in (183, 203, 567)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml
from standalone_topology_prefixes import body_width, component, prefix

def tag(b,p):
    return 32768 <= H(b,p) < 65535

def H(b,p):return struct.unpack_from('<H',b,p)[0]
def U(b,p):return struct.unpack_from('<I',b,p)[0]
def array(b,p,z):
 if p+50>z or not tag(b,p)or (U(b,p+2),U(b,p+6),U(b,p+15))!=(1,0,3):
  return None
 n=U(b,p+10)
 if not 1<=n<=40 or p+48+n*2>z:return None
 if b[p+22:p+38]!=bytes.fromhex('7dc39425ad49b254')*2:return None
 e=p+38+n*2
 A=struct.unpack_from('<'+'H'*n,b,p+38)
 if A[0]!=0 or not all(0<q<32767 for q in A[1:])or any(b[e:e+10]):
  return None
 return p,e+10,A
open0=re.compile(rb'\x01\x00[\x00-\xff][\x80-\xfe]\x01\x00\x00\x00')
def lead(b,a):
 if a<16 or a+401>len(b) or any(b[a:a+20]):
  return None
 x,y,z,h,i,j,k=struct.unpack_from('<4H3I',b,a-16)
 if y or not (32768<=x<65535 and 32768<=z<65535 and 0<h<32767 and j and not k):
  return None
 return i
def one(b,c,a,z):
 if b[z-7:z-4]!=b'\x01\x01\0' or not tag(b,z-4)or not tag(b,z-2):return None
 w=body_width(c);q=z+5+w
 if q+38>len(b)or not prefix(b,q)or component(b,q,w)!=z+2:return None
 x=a+96
 j=array(b,x,z)
 if j is None or j[1]!=a+156 or len(j[2])!=6:return None
 v=array(b,j[1],z)
 if v is None or len(v[2]) not in (6,10):return None
 if len(v[2])==10 and z-a!=401 or len(v[2])==6 and z-a not in (389,393):return None
 t=v[1]+10
 if b[t-10:t-8]!=bytes(2) or b[a+20:a+60]!=b[t-8:t+32]:
  return None
 if not all(y==x+2 for L in (j,v)for x,y in zip(L[2][1:],L[2][2:]))or v[2][1]!=j[2][-1]+3:return None
 return x,j,v,t,q
def main(root,maps,out):
 C=Counter();R=[]
 for f in inputs(root,maps):
  c=f['version'];h=f['sha']
  if c!=9000:continue
  C['parts']+=1
  S={x['type']:x for x in f['streams']}
  K={(int(q.get('id')),q.get('Name')):q.tag for q in xml(S.get('KeyWords')or S.get('KeyWords__ZLB'))if q.get('id')and q.get('Name')}
  ids={k[0]for k in K}
  for q0 in f['streams']:
   if q0['type']!='Config-N-ResolvedFeatures':continue
   b=q0['data'];i=q0['id'];C['streams']+=1
   N=None
   for m in open0.finditer(b):
    a=m.start()-20
    j=lead(b,a)
    if j is None or j not in ids:continue
    rows=[(a+w,q)for w in (389,393,401)if(q:=one(b,c,a,a+w))is not None]
    C['heads']+=1
    if not rows:continue
    if len(rows)!=1:raise ValueError('ambiguous envelope')
    z,(_,o,k,t,e)=rows[0]
    C['agree']+=1
    start=U(b,0)
    C['resolvedFeatureIndexScope']+=0<start<32767 and min(o[2][1],k[2][1])>=start
    control=sum(one(b,c,a,z+d)is not None for d in (-4,-2,2,4))
    C['shiftedEnds']+=control
    if N is None:N=[(p,k,K[k,n])for p,_,k,n in candidates(b,features_tag(b))if(k,n)in K]
    preceding=[q for q in N if q[0]<a]
    if not preceding:continue
    _,context,kind=preceding[-1]
    R.append(dict(context=context,kind=kind,file=h,stream=i,code=c,at=a,end=z,source=j,first=a+28,copy=t,nextRef=e,
                  earlierIndexStart=start,lists=[o,k],shiftedEnds=control))
 out.write_text(json.dumps(dict(counts=C,rows=sorted(R,key=lambda r:(r['file'],r['stream'],r['at']))),separators=(',',':'),sort_keys=True)+'\n')
 print(C)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
