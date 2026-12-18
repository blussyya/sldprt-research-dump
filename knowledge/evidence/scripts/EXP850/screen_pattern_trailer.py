"""EXP-850. Screen a separate corpus for the patterned sketch trailer."""
from collections import Counter
import json,re,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (837,537,193)]
from read_versioned_split_selections import inputs,broad
from tolerance_in_sketch_lists import dim
from relations import relation
from arrays import u16
PAT=bytes.fromhex('00000200ffffffff0c000000')
N='\xff\xff\x01\x00\x12\x00sgLinearPattCntDim'.encode('latin1')
def candidate(b,p,c,stop):
 for _ in range(4):
  n=u16(b,p);p+=2
  assert n<=1500
  for j in range(n):
   p,_=dim(b,p,c,'measured'); assert p<stop
 R=[]
 for ar in (1,2,3):
  a=p;n=u16(b,p);p+=2
  assert n<=2000
  for j in range(n):
   p,_,_,_=relation(b,p,c,ar);assert p<stop
  R.append((a,p,n))
 return p,R
C=Counter();e=[];hist=Counter()
for f in inputs(*map(Path,sys.argv[1:3])):
 c=f['version'];C['file']+=1
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data'];C['RF']+=1
  S=[q.start() for q in re.finditer(re.escape(PAT),b)]
  if not S:continue
  C['marker RF']+=1;C['marker instances']+=len(S)
  if N in b:C['literal pattern class']+=1
  for A in broad(b,c):
   off=A[1]+30
   if off+8>=len(b) or not b[off-30:off]==bytes(30) or b[off:off+8]==bytes(8):continue
   C['marker sketch records']+=1
   try:p,R=candidate(b,off,c,len(b))
   except (AssertionError,IndexError,UnicodeError,struct.error,ValueError):continue
   C['closed prefix']+=1
   if p in S:
    x=b.find(N,p,min(len(b),p+10000)); e.append([f['sha'][:8],s['id'],c,A[0],p,R,x]); C['closed exact marker']+=1
   else:hist[b[p:p+12].hex()]+=1
print(json.dumps({'count':C,'hits':e,'otherTrailers':hist},indent=2))
