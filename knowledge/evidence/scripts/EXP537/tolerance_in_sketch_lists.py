"""EXP-537. Walk dimension tolerances through counted sketch lists."""
from collections import Counter, defaultdict
from pathlib import Path
import json,math,struct,sys
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,191,192,193,214,216)]
from arrays import arrays,inputs,u16,u32
from dimensions import object_tag
from lists import KNOWN,walk,relation_lists
from manager import string
from virtual import recover
MORE={'sgOffsetDim','sgSkOffsetDim','sgOneEntAnglDim','sgValG3Dim'}
def dim(b,p,c,mode):
 start=p
 a,tag,kind=object_tag(b,p)
 assert kind in KNOWN or kind in MORE or kind is None, str(kind)
 assert u32(b,a)==0,'object word'
 p,ptag,name=object_tag(b,a+4)
 if u16(b,p)==0:
  q=p+2
 else:
  assert u16(b,p)>=0x8000 and b.startswith(b'\xff\xfe\xff',p+2),'parameter name'
  q,label=string(b,p+2)
  assert len(label)<=128 and '\0' not in label
 assert b[q+8:q+12]==b'\xff'*4,'param sentinel'
 assert name in ('moLengthParameter_c','moAngleParameter_c',None),'param '+str(name)
 v=q+(22 if c>=10000 else 18 if c>=7000 else 14)
 assert math.isfinite(struct.unpack_from('<d',b,v)[0]),'value'
 shift=0
 keep=None
 if mode!='skipTolerance' and u16(b,v+9)>=0x8000:
  tc=v+9
  tb,tag,tclass=object_tag(b,tc)
  if tclass in (None,'moDimTolerance_c') and b[tb+33:tb+41]==b'\0\0\0\0\0\0\xf0?' and b[tb+71:tb+79]==b'\0\0\0\0\0\0\xf0?' and b[tb+49:tb+57]==bytes.fromhex('fffeff00fffeff00'):
   width=87 if c<10000 else 107
   assert c<10000 or b[tb+93:tb+105]==bytes.fromhex('fffeff00fffeff00fffeff00'),'tolerance suffix strings'
   shift=tb-tc+width
   keep=[tc,tb,tb+width,tclass]
 o=v+8+(21 if c<10000 else 23 if c<18000 else 24)+shift
 typ,number,flag=struct.unpack_from('<IHH',b,o)
 assert 0<typ<=100 and number in (2,3) and flag in (0,1),'handle header'
 prefix=14 if c<10000 else 12
 p=o+prefix
 handles=[]
 if typ in (16,47):
  assert number==2 and u16(b,p)<=3 and u16(b,p+2)<=3, 'offset sentinels'
  end=p+(2 if mode=='shortOffset' else 6 if mode=='longOffset' else 4)
  form='offset'
 else:
  count=3 if typ==43 else number if mode=='useWord' else 2
  if typ==43 and mode=='countG3':count=number
  for j in range(count):
   h=p
   if u16(b,p)==0 and kind in (None,'sgAnglDim','sgOneEntAnglDim'):
    p+=2
    handles.append([h,p,None,None])
    continue
   p,t,handle=object_tag(b,p)
   if handle=='sgEntHandle' or b.startswith(bytes.fromhex('7f77feffffffffff'),p):
    assert (j==1 or number==3),'empty entity handle order'
    slot=None
    p+=12
   else:
    assert b[p+2:p+6]==b'\xff'*4,'handle sentinel '+str(typ)
    slot=u16(b,p)
    p+=10 if c>=7000 else 6
   handles.append([h,p,handle,slot])
  circle=kind in ('sgCircleDim','sgSameCircleDim') or (kind is None and typ in (3,15))
  if typ==43:
   assert 0<=u16(b,p)<=3,'G3 footer'
   end=p+(4 if mode=='longG3' else 2)
   form='G3'
  else:
   end=p+(34 if c>=8000 or c>=7000 and circle else 4 if circle else 10)
   if not circle and kind not in ('sgAnglDim','sgOneEntAnglDim'):
    assert all(1<=u16(b,p+k)<=3 for k in (0,2)),'ordinary footer words'
   form='wordThree' if number==3 else 'standard'
 return end,[start,a,v,o,p,end,kind,typ,number,flag,form,handles,keep]
def newwalk(b,p,c,stop,mode='measured'):
 dims=[]
 for _ in range(4):
  a=p;n=u16(b,p);p+=2
  assert n<=1500,'dimension count'
  rr=[]
  for i in range(n):
   p,row=dim(b,p,c,mode)
   assert p<=stop,'outside dimension'
   rr.append(row)
  dims.append([a,p,rr])
 assert any(k[2] for k in dims),'empty'
 q,rels=relation_lists(b,p,c,stop)
 return q,dims,rels
def report(root,maps):
 counts=defaultdict(Counter);fails=Counter();ds=Counter();out=[]
 for f in inputs(root,maps):
  d,c=f['sha'][:8],f['version'];g=counts[c]
  for s in f['streams']:
   if s['type']!='Config-N-ResolvedFeatures':continue
   i,b=s['id'],s['data']
   a0=list(arrays(b,c));aa,_=recover(b,c,a0)
   choices=sorted(a0+[u[0] for u in aa],key=lambda u:u[0])
   for j,(a,z,*_) in enumerate(choices):
    stop=choices[j+1][0] if j+1<len(choices) else len(b)
    if z+38>=stop or b[z:z+30]!=bytes(30) or b[z+30:z+38]==bytes(8):continue
    g['candidates']+=1
    try:
     old,_,_=walk(b,z+30,c,stop)
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
     old=None
    try:
     p,ds0,rr=newwalk(b,z+30,c,stop)
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error) as e:
     fails[c,bool(old),str(e)]+=1
     if old: g['lostOld']+=1
     continue
    if old:
     g['sameOld' if p==old else 'differentOld']+=1
     continue
    special=[r for _,_,rows in ds0 for r in rows if r[-1]]
    if not special:
     g['closedWithoutTolerance']+=1
     continue
    g['new']+=1
    g['toleranceRows']+=len(special)
    for row in special:
     tc,tb,tend,declared=row[-1]
     g['toleranceBodyWidth'+str(tend-tb)]+=1
     g['candidateMode'+str(u32(b,tb))]+=1
     a0,a1=struct.unpack_from('<dd',b,tb+8)
     g['nonzeroFirstOrSecondF64']+=bool(a0 or a1)
     g['bothF64Finite']+=math.isfinite(a0) and math.isfinite(a1)
     g['oppositeNonzeroF64']+=bool(a0) and a0==-a1
    g['literalTolerance']+=sum(r[-1][-1]=='moDimTolerance_c' for r in special)
    g['bytesWalked']+=p-z-30
    g['relations']+=sum(len(r[3]) for r in rr)
    try:
     alt,_,_=newwalk(b,z+30,c,stop,'skipTolerance')
     g['withoutToleranceSameEnd']+=alt==p
     g['withoutToleranceOtherEnd']+=alt!=p
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
     g['withoutToleranceRejected']+=1
    for _,_,rows in ds0:
     for row in rows:ds[c,row[6] or '?',row[7],row[8],row[10]]+=1
    out.append([d,i,c,a,z,p,ds0,rr])
 print(json.dumps(dict(totals=sum(counts.values(),Counter()),byCode={c:v for c,v in counts.items() if v},failures=[[*k,n] for k,n in sorted(fails.items())],types=[[*k,n] for k,n in sorted(ds.items())],rows=sorted(out)),sort_keys=True,indent=2))
if __name__=='__main__':report(*map(Path,sys.argv[1:]))
