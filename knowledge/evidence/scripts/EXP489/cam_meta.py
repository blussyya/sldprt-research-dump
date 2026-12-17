"""EXP-489. Identify bounded metadata prefixes in CAMWorks archives."""
from collections import Counter,defaultdict
from pathlib import Path
import json,struct,sys,re
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,206,377)]
from arrays import inputs,u16,u32
from cam import CANDIDATE
from cam_configuration_index import text,DATE,declaration
BASE=b'\x04\x80\x05\x80\x00\x00'
TAIL=struct.pack('<IIH',0,0xffffffff,0)
NEXT=struct.pack('<Id',0,1.0)
def wrapper(b,p,z):
 start=p
 hasParent=b[p:p+6]!=BASE
 if hasParent:
  if not 0x8000<=u16(b,p)<65535:return
  p+=2
 if b[p:p+6]!=BASE:return
 p+=6;rr=[];v=[]
 try:
  for _ in range(4):
   q,x=text(b,p);rr.append([p,q]);v.append(x);p=q
  if any(x and not DATE.fullmatch(x) for x in v[2:]):return
  if any(len(x)>350 or not all(ch.isprintable() for ch in x) for x in v):return
  word16=u16(b,p+8)
  if u32(b,p) not in (0,1,2,3,4,5) or u32(b,p+4):return
  head=p;p+=10
  q,x=text(b,p);rr.append([p,q]);v.append(x);p=q
  if b[p:p+10]!=TAIL:return
  q,x=text(b,p+10);rr.append([p+10,q]);v.append(x)
  if q>z or any(len(t)>350 or not all(ch.isprintable() for ch in t) for t in v[4:]):return
 except (AssertionError,ValueError,struct.error,IndexError,UnicodeError):return
 return start,q,rr,head,hasParent,word16,v

def main(root,maps):
 classes=defaultdict(Counter);total=Counter();schema=Counter();samples=defaultdict(list);anchors=[]
 for f in inputs(root,maps):
  d,c=f['sha'][:8],f['version']
  for s in f['streams']:
   if s['type']!='GSSLMachineWorks':continue
   total['streams']+=1
   b=s['data']
   if len(b)<20:continue
   ver=round(struct.unpack_from('<f',b,8)[0],2)
   bodies=[q for j in range(1,65) if (q:=declaration(b,'MWDocument',schema=j))]
   if len(bodies)!=1:
    total['withoutUniqueDocumentDeclaration']+=1
    continue
   total['streamsWithDocument']+=1
   start=bodies[0][1]
   L=[]
   for m in CANDIDATE.finditer(b,start):
    n=m[2][0];q=m.start()+6+n
    if len(m[3])>=n:L.append((m.start(),q,m[3][:n].decode(),m[1][0]))
   known=[];baseStarts=set(); local=[]
   for idx,((a,p,cl,sc),(z,y,nextC,nextSchema)) in enumerate(zip(L,L[1:])):
    total['declarationsTested']+=1
    classes[cl]['found']+=1
    work=wrapper(b,p,z)
    if not work:continue
    p,e,q,h,parent,word16,v=work
    total['readWrappers']+=1
    total['withoutParentTag']+=not parent
    total['secondAndFifthSame']+=v[1]==v[4]
    total['sameNonemptySecondAndFifth']+=bool(v[1]) and v[1]==v[4]
    total['sixthEqualsClass']+=v[5]==cl
    total['oneOrBothDatesPresent']+=bool(v[2]) or bool(v[3])
    total['datesMatch']+=bool(v[2]) and v[2]==v[3]
    total['word16Nonzero']+=word16!=0
    total['endsAtFollowingLiteralClass']+=e==z
    total['bytes']+=e-p
    sentinel=q[4][1]
    total['sentinelAtShiftedStart']+=sum(b[sentinel+d:sentinel+d+10]==TAIL for d in (-2,2))
    g=classes[cl];g['checked']+=1;g['sameSecondFifth']+=v[1]==v[4];g['nonzeroId']+=word16>0
    g['follows'+nextC]+=1
    g['repeatedClassSuffix']+=v[5]==cl
    g['pair'+str(u32(b,h))]+=1
    g['postBytes'+str(z-e)]+=1
    g['base'+str(parent)]+=1
    g['exactTail']+=b[e:z]==NEXT
    g['shiftLeftLooksSame']+=bool(wrapper(b,p-2,z))
    g['shiftRightLooksSame']+=bool(wrapper(b,p+2,z))
    if len(samples[cl])<4:samples[cl].append((d,c,ver,a,p,e,z,nextC,[len(t) for t in v],word16))
    anchors.append([d,s['id'],c,cl,sc,a,p,e,q,h,parent,word16,[v[1]==v[4],v[5]==cl],z-e])
    local.append((p,e))
    baseStarts.add(p+2*parent)
    known.append((idx,word16,cl))
   for m in re.compile(re.escape(BASE)).finditer(b,start):
    p=m.start()
    if p in baseStarts:continue
    total['otherBaseMarkerCandidates']+=1
    work=wrapper(b,p,len(b))
    if not work:continue
    a,e,q,h,parent,word16,v=work
    total['otherWellFormedCandidates']+=1
    assert a==p and not parent
    if v[1]!=v[4]:
     total['otherDifferingStringCopies']+=1
     continue
    if any(a<z and x<e for x,z in local):
     total['otherOverlapsLiteralWrapper']+=1
     continue
    total['otherCheckedWrappers']+=1
    total['otherWrapperBytes']+=e-a
    sentinel=q[4][1]
    total['sentinelAtShiftedStart']+=sum(b[sentinel+d:sentinel+d+10]==TAIL for d in (-2,2))
    total['otherWrapperNonemptyCopy']+=bool(v[1])
    anchors.append([d,s['id'],c,None,None,None,a,e,q,h,parent,word16,[True,False],None])
    local.append((a,e))
   for l,r in zip(known,known[1:]):
    if 0 not in (l[1],r[1]):
     total['adjacentWordsIncrease']+=l[1]<r[1]
     total['adjacentNonzeroWordPairs']+=1
     schema[r[1]-l[1]]+=1
 print(json.dumps(dict(counts=total,classes=classes,samples=samples,ranges=sorted(anchors,key=lambda t:(t[0],t[1],t[6])),wordDeltas=schema),indent=2,sort_keys=True))
if __name__=='__main__':main(*map(Path,sys.argv[1:3]))
