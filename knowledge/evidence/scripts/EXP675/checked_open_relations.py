from collections import Counter,defaultdict
import json,math,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,192,193,216,416,537)]
from arrays import inputs,arrays,u16,u32
from virtual import recover
from relations import relation,endpoints
from coincident_relation_helpers import read
from tolerance_in_sketch_lists import dim,newwalk

BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
MARK=b'\xff'*8
def lists(b,p,code,stop):
 # The three ordinary counted lists come before the optional pattern lists.
 groups=[]
 helpers=[]
 for arity in (1,2,3):
  at=p;n=u16(b,p);p+=2
  assert n<=2000
  start=p;rr=[]
  for _ in range(n):
   last=p;helper=None
   try:
    z,kind,off,hh=relation(b,p,code,arity)
    if arity==2:assert b[z-32:z-24]==MARK
   except BAD:
    assert arity==2
    z,kind,off,hh,state,helper=read(b,p,code)
    assert helper or state!=2
    if helper:helpers.append([p,z,kind,off,hh,helper])
   assert z>p and z<=stop
   rr.append([p,z,kind,off,hh])
   p=z
  groups.append([at,start,p,arity,rr])
 assert p+12<=stop
 if helpers:
  assert any(h[-1][-2]=='suObArray' for h in helpers)
  assert any(x[-1]=='sgDimEntityHelpData_c' for h in helpers for x in h[-1][4])
 return p,groups,helpers
def parse(b,p,code,stop):
 dims=[]
 for j in range(4):
  a=p;n=u16(b,p);p+=2
  assert n<=1500
  rr=[]
  for _ in range(n):
   p,r=dim(b,p,code,'measured')
   assert p<=stop
   rr.append(r)
  dims.append([a,p,rr])
 assert any(x[2] for x in dims)
 return p,dims

counts=Counter(); rows=[]; fields=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  i,b=s['id'],s['data']
  try:
   choices=list(arrays(b,c));more,_=recover(b,c,choices);choices.sort()
   choices=sorted(choices+[x[0] for x in more],key=lambda r:r[0])
  except BAD:continue
  for j,(a,z,points,lines,arcs,*_) in enumerate(choices):
   stop=choices[j+1][0] if j+1<len(choices) else len(b)
   if z+38>=stop or b[z:z+30]!=bytes(30) or b[z+30:z+38]==bytes(8):continue
   try:
    p,dd=parse(b,z+30,c,stop)
    q,rr,helpers=lists(b,p,c,stop)
   except BAD:continue
   if not any(x[-1] for x in rr):continue
   try:
    old,*_=newwalk(b,z+30,c,stop)
   except BAD:
    old=None
   if old==q:continue
   if old is not None:continue
   pts=[struct.unpack_from('<2d',b,r[3]+2) for r in points]
   g=Counter()
   for start,end,kind,off,hh in rr[0][-1]:
    if kind not in (4,5):continue
    slot=hh[0][1]
    axis=1 if kind==4 else 0
    E=endpoints(b,lines,pts,slot)
    if E is None:continue
    g['axisTests']+=1;yes=abs(E[0][axis]-E[1][axis])<=1e-9
    g['axisMatches']+=yes;g['axisWrongDirection']+=abs(E[0][1-axis]-E[1][1-axis])<=1e-9
    for shift in (-1,1):
     ep=endpoints(b,lines,pts,slot+shift) if slot+shift>=0 else None
     if ep is not None:
      g['shiftTests']+=1;g['shiftMatches']+=abs(ep[0][axis]-ep[1][axis])<=1e-9
   tagged=(b[q:q+10]==bytes(10) and u16(b,q+10)>=0x8000)
   if not tagged and (g['axisTests']<2 or g['axisTests']!=g['axisMatches'] or g['axisWrongDirection']):continue
   if tagged:continue
   if helpers:continue
   counts.update(g)
   counts['newLists']+=1
   rows.append([d,i,c,a,z,p,q,tagged,[len(x[-1]) for x in rr],g,[[u,v,k] for u,v,k,*_ in helpers],
                b[q:q+12].hex()])
   counts['nowBounded']+=q-p
   counts['pairs']+=len(rr[1][-1])
   spans=[]
   def add(a,z,k):
    if a<z:spans.append([a,z,'sketchRelation.'+k])
   for at,start,last,arity,recs in rr:
    assert start==at+2
    add(at,start,'listCount')
    cursor=start
    for x,e,k,off,handles in recs:
     assert x==cursor
     t=x+off
     h=t+(16 if off==26 else 14)
     add(x,t,'prefixFieldsUnknown')
     add(t,t+4,'typeWord')
     add(t+4,h,'beforeHandlesUnknown')
     for raw,slot,name in handles:
      body=(h+6+u16(b,h+4)) if raw==65535 else h+2
      assert u16(b,body)==slot and b[body+2:body+6]==b'\xff'*4
      add(h,body,'handleClass')
      add(body,body+2,'handleSlot')
      add(body+2,body+6,'handleMinusOne')
      h=body+6
      if c>=7000:
       assert u32(b,h)==0
       add(h,h+4,'handleZeroWord')
       h+=4
     if arity==2:
      assert e-h==40 and b[h+8:h+16]==MARK
      add(h,h+8,'afterPairWordsUnknown')
      add(h+8,h+16,'pairMinusOneWords')
      add(h+16,e,'pairTailUnknown')
     else:
      assert e-h==(0 if arity==1 else 6)
      add(h,e,'afterTripleWordsUnknown')
     cursor=e
    assert cursor==last
   assert spans[0][0]==p and spans[-1][1]==q and all(v[1]==w[0] for v,w in zip(spans,spans[1:]))
   fields.append([d,i,spans])

print(json.dumps(dict(counts=counts,rows=sorted(rows),fields=sorted(fields)),indent=2))
