"""Compare embedded sketch dimension slots with compiled values and geometry."""
from collections import Counter,defaultdict
from pathlib import Path
import json,struct,sys
S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f'EXP{n}')for n in (183,191,192,214,1040)]
from arrays import arrays,u16
from virtual import recover
from dimensions import CLASS,dimension,measure,object_tag
from check_operand_headers import net,original,string
BAD=(AssertionError,UnicodeError,IndexError,struct.error,ValueError)
KINDS={1:('sgPntPntDist','sgPntPntHorDist','sgPntPntVertDist','sgLLDist','sgPntLineDist'),
       41:('sgLLDist','sgPntLineDist'),15:('sgCircleDim',),3:('sgCircleDim',)}
def arrays0(b,c):
 try:
  A=list(arrays(b,c));R,_=recover(b,c,A)
 except BAD:return []
 return sorted([*A,*(q[0]for q in R)],key=lambda q:q[1])
def run(B,proof,out):
 W=defaultdict(list)
 for r in proof['rows']:
  if r['kind']=='long':W[r['file'],r['stream']].append(r)
 C=Counter();O=[]
 for h,c,i,b,_,_ in B:
  Q=W.pop((h,i),[])
  if not Q:continue
  AA=arrays0(b,c)
  for q in Q:
   start,stop=q['tag'],q['text']
   P0=[a for a in AA if start<a[0]<a[1]<stop]
   C['references']+=1
   if not P0:continue
   _,name=string(b,stop)
   name=name.strip('"').split('@')[0]
   value=struct.unpack_from('<d',b,start+8)[0]
   C['withEmbeddedSketch']+=1
   hit0=[]
   for j,A in enumerate(P0):
    endSketch=A[1]
    limit=P0[j+1][0]if j+1<len(P0)else stop
    for a0 in range(endSketch,limit-42):
     tg=u16(b,a0)
     if not (0x8000<=tg<0xffff and b[a0+2:a0+6]==bytes(4)):continue
     try:
      at,o,z,k,typ,flag,v,slots=dimension(b,a0+2,c,'sgPntPntDist',True)
     except BAD:continue
     if z>limit or k!=name:continue
     pos=[]
     for kind in KINDS.get(typ,()):
      Y=measure(b,A,kind,slots)
      if Y is None:continue
      y=2*Y if kind=='sgCircleDim' and typ==15 else Y
      if abs(y-abs(value))<=1e-9:
       pos.append((kind,abs(y-abs(value))))
     eq=struct.pack('<d',v)==struct.pack('<d',value)
     C['matchesParameterName']+=1
     C['matchesValueBits']+=eq
     C['coincidesWithGeometry']+=bool(pos)
     paramEnd,_,_=object_tag(b,a0+6)
     nameEnd,_=string(b,paramEnd+2)
     first=o+(14 if c<10000 else 12)
     span=[]
     p=first
     for slot in slots:
      begin=p
      u,tg,ty=object_tag(b,p)
      assert tg==slot[0]
      p=u+(12 if slot[1] is None else 10 if c>=7000 else 6)
      span.append([begin,u,p])
     assert p==z
     shifted=0
     for x0 in (-4,-2,2,4):
      try: a1,o1,z1,k1,typ1,flag1,v1,slots1=dimension(b,a0+2+x0,c,'sgPntPntDist',True)
      except BAD:continue
      shifted+=k1==name and struct.pack('<d',v1)==struct.pack('<d',value)
     C['shiftedReadMatches']+=shifted
     shiftedGeometry=0
     for kind0,_ in pos:
      sh=measure(b,A,kind0,slots)
      if typ==15 and kind0=='sgCircleDim':sh*=2
      shiftedGeometry+=abs(sh-abs(value)-1e-6)<=1e-9
     C['shiftedValueMatches']+=shiftedGeometry
     hit0.append(dict(at=a0,valueAt=at,slotPrefix=o,end=z,type=typ,flag=flag,relSlots=slots,
                      parameterEnd=paramEnd,nameEnd=nameEnd,handles=span,
                      shiftedReads=shifted,shiftedValue=shiftedGeometry,
                      namedValueExact=eq,valueResidual=abs(v-value),geometryTypes=pos,embeddedAt=A[0]))
   C['withMatchingName']+=bool(hit0)
   C['withValueAndGeometry']+=any(r['namedValueExact'] and r['geometryTypes'] for r in hit0)
   O.append(dict(file=h[:8],stream=i,code=c,start=start,end=stop,candidates=hit0))
 assert not W
 print(C)
 out.write_text(json.dumps(dict(counts=C,rows=O),sort_keys=True,separators=(',',':'))+'\n')
mode=sys.argv[1];Q=json.load(open(sys.argv[2]));out=Path(sys.argv[3])
if mode=='original':run(original(*map(Path,sys.argv[4:6])),Q,out)
else:
 with open(sys.argv[4])as fp:run(net(fp),Q,out)
