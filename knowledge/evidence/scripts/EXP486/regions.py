"""EXP-486. Read region handle lists and check their sketch chains."""
from bisect import bisect_left
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import json,re,struct,sys
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,192,213,474)]
from arrays import inputs,arrays,u16,u32
from virtual import recover
from profile_wire_prefix import declared
from chains import closed,TAIL
R=declared('moSketchRegion_c')
C=declared('moSketchChain_c')
def tagged(b,p):
 t=u16(b,p)
 if t!=65535:
  assert t==0 or 32768<=t<65535
  return p+2,t
 assert u16(b,p+2)==1
 n=u16(b,p+4);v=b[p+6:p+6+n].decode('ascii')
 assert 4<=n<=80 and re.fullmatch('[A-Za-z][A-Za-z_0-9]*',v)
 return p+6+n,v
def region(b,p,c,outer):
 assert u16(b,p)==outer
 n=u16(b,p+2);p+=4
 assert 1<=n<=3000
 refs=[]
 for _ in range(n):
  a=p
  p,t=tagged(b,p)
  if not t:
   refs.append([a,p,t,None])
   continue
  assert isinstance(t,int) or re.fullmatch('sg[A-Za-z_0-9]+Handle[A-Za-z_0-9]*',t)
  assert u32(b,p+2)==0xffffffff and (c<7000 or u32(b,p+6)==0)
  q=p+(10 if c>=7000 else 6)
  refs.append([a,q,t,u16(b,p)])
  p=q
 return p,refs
def group(b,a,c,reused=None):
 o,n=struct.unpack_from('<HH',b,a)
 assert 0x8000<=o<65535 and 1<=n<=3000
 p=a+4;j=[]
 for i in range(n):
  k,t=tagged(b,p)
  if i==0 and reused is None:
   assert t=='moSketchRegion_c'
  else:
   assert isinstance(t,int) and t>=32768
   if reused is None:reused=t
   assert t==reused
  z,records=region(b,k,c,o)
  j.append([p,k,z,records]);p=z
 return p,j,reused,o

def chains(b,z):
 endings=[]
 for width in (30,28):
  p=z+width
  if b[z:p]!=bytes(width):continue
  n,m=struct.unpack_from('<II',b,p)
  if not 1<=n<=3000 or n!=m:continue
  p+=8; rows=[]
  try:
   tag=None
   for i in range(n):
    a=p;p,v=tagged(b,p)
    if i==0:
     assert isinstance(v,int) or v=='moSketchChain_c'
    else:
     assert isinstance(v,int) and (tag is None or tag==v)
     tag=v
    n0=u16(b,p);assert 1<=n0<=3000
    ids=struct.unpack_from(f'<{n0}I',b,p+2)
    q=p+2+4*n0
    assert all(0<k<100000 for k in ids) and TAIL.match(b,q+10) and u16(b,q)==1
    assert q+60<=len(b)
    p=q+60
    rows.append([a,p,ids])
   endings.append([width,p,rows])
  except (ValueError,AssertionError,struct.error,IndexError,UnicodeError):continue
 return endings[0] if len(endings)==1 else None

def slots(b,s):
 tables={}
 for typ,segs in zip(('line','arc'),s[3:5]):
  ins=[]
  for _,p,_,q,f,_ in segs:
   x,y=struct.unpack_from('<HH',b,q)
   ins.append((u32(b,p),u32(b,p+4),x,y) if not u32(b,f)&1 and max(x,y)<len(s[2]) else None)
  tables[typ]=ins
 return tables

def permutations(l):
 if not l:return set()
 return {tuple(v[i:]+v[:i]) for v in (l,l[::-1]) for i in range(len(l))}

def compare(g,region_rows,chain,tables):
 tags={}
 for _,_,_,R in region_rows:
  for _,_,tag,id in R:
   if id is not None:tags.setdefault(tag,set()).add(id)
 comb={}
 for tag,ids in tags.items():
  comb[tag]=[name for name,t in tables.items() if (not isinstance(tag,str) or name in tag.lower())
   and all(id<len(t) and t[id] for id in ids)]
 g['groupsAllHandlesFitLineArcSlots']+=bool(comb) and all(comb.values())
 for _,_,_,rs in region_rows:
  ids=[x[3] for x in rs]
  if None in ids:continue
  tags=list(dict.fromkeys(r[2] for r in rs))
  for shift in (0,1):
   opts={}
   for t in tags:
    ids0={r[3]+shift for r in rs if r[2]==t}
    opts[t]=[name for name,l in tables.items() if (not isinstance(t,str) or name in t.lower())
        and all(id<len(l) and l[id] for id in ids0)]
   if len(tags)>4:continue
   n=0; cm=0; idm=0
   for v in product(*(opts[t] for t in tags)):
    if len(v)!=len(set(v)):continue
    lookup=dict(zip(tags,v))
    rows=[tables[lookup[t]][id+shift] for _,_,t,id in rs]
    by_i={i:[p[2:4]] for i,p in enumerate(rows)}
    n+=closed(list(by_i),by_i) is True
    idsP=[r[0] for r in rows];idsSeg=[r[1] for r in rows]
    if chain:
     cm+=tuple(idsP) in chain
     idm+=tuple(idsSeg) in chain
   if shift==0:
    g['regionsWithClosedSlotMapping']+=n>0
    g['regionsWithUniqueClosedSlotMapping']+=n==1
    g['regionsWithChainAgreement']+=cm>0
    g['regionsWithChainAgreementBySegmentId']+=idm>0
   else:
    g['regionsWithClosedShiftedSlotMapping']+=n>0
    g['regionsWithShiftedSlotChainAgreement']+=cm>0

def analyze(root,maps):
 g=Counter(); by=defaultdict(Counter); result=[]
 for f in inputs(root,maps):
  code=f['version']
  for st in f['streams']:
   if st['type']!='Config-N-ResolvedFeatures':continue
   b=st['data']
   lits=[m.start()-4 for m in re.finditer(re.escape(R),b)]
   if not lits:continue
   base=list(arrays(b,code)); ext,_=recover(b,code,base)
   kk=sorted(base+[x[0] for x in ext],key=lambda r:r[1]); ends=[x[1] for x in kk]
   expanded={}
   seen=set()
   local=[]
   for a in lits:
    z,regions,reuse,outer=group(b,a,code)
    if reuse:expanded.setdefault((outer,reuse),a)
    follow=chains(b,z)
    local.append([f['sha'][:8],st['id'],code,a,z,regions,'literal',follow[:2] if follow else None])
    seen.add(a)
   for (outer,reuse),decl in expanded.items():
    needle=struct.pack('<H',outer)
    for mm in re.finditer(re.escape(needle),b):
     a=mm.start()
     if a<=decl or a in seen or a+6>len(b) or u16(b,a+4)!=reuse:continue
     try:z,regions,_,_=group(b,a,code,reuse)
     except (ValueError,AssertionError,struct.error,IndexError,UnicodeError):continue
     chain=chains(b,z)
     if not chain:continue
     local.append([f['sha'][:8],st['id'],code,a,z,regions,'reused',chain[:2]])
     seen.add(a)
   local.sort(key=lambda x:x[3])
   assert all(x[4]<=y[3] for x,y in zip(local,local[1:]))
   result.extend(local)
   for d,i,c,a,z,regions,mode,suffix in local:
    q=by[c]
    q[mode+'Groups']+=1;q[mode+'Regions']+=len(regions);q[mode+'Bytes']+=z-a
    q['handleTags']+=sum(len(j[3]) for j in regions)
    q['nonNullHandles']+=sum(r[3] is not None for j in regions for r in j[3])
    c0=chains(b,z)
    q['followingChainGroups']+=bool(c0)
    q['regionsWithFollowingChainGroups']+=len(regions) if c0 else 0
    if c0:q['followingChains']+=len(c0[-1]);q['chainMarkerWidth'+str(c0[0])]+=1
    target=bisect_left(ends,a)-1
    if target>=0:
     q['groupsWithEarlierLineArcTable']+=1
     ch=set()
     if c0:
      for _,_,ids in c0[-1]: ch.update(permutations(list(ids)))
     compare(q,regions,ch,slots(b,kk[target]))
 for q in by.values():g.update(q)
 g['partsWithLists']=len({x[0] for x in result})
 g['streamsWithLists']=len({tuple(x[:2]) for x in result})
 return {'counts':g,'byCode':by,'tables':sorted(result)}

if __name__=='__main__':
 print(json.dumps(analyze(*map(Path,sys.argv[1:3])),indent=2,sort_keys=True))
