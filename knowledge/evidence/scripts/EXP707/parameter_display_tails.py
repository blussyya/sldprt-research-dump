"""Find the checked display tail inside long named-parameter intervals."""
from collections import Counter,defaultdict
from pathlib import Path
import lzma
import gzip,json,re,struct,sys,math

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,191,195,203,271,336,564)]
from parameters import short as parameters, features_tag,inputs,keyword,candidates,CONFIG,headers
from display_handle_repeats import WIDTH,FIXED,short,strings,u32,bounds
from post_favourite_settings import IDENTITY,WIDE_EMPTY
from parameter_handle_bodies import pmi

BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
D=struct.Struct('<d'); L=re.compile(rb'\xff\xfe\xff')
WORDS=bytes.fromhex('00000000ffffffff')
W=defaultdict(set); C=Counter(); Q=Counter(); R=[]
if len(sys.argv)>3:
 gate=Path(sys.argv[3])
 data=lzma.open(gate,'rt') if gate.suffix=='.xz' else gate.open()
 with data as source:
  limits=json.load(source)['rows']
 for r in limits:
  if r[4]-r[3]>500:W[r[0],r[1]].add((r[3],r[4]))
K=defaultdict(set)
for a in (336,358):
 for r in json.load(gzip.open(P/f'EXP{a}'/'ranges.json.gz','rt')):
  K[r[0][:8],r[1]].add(r[3]+10 if a==358 else r[3])
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if c not in WIDTH or W and not any(k[0]==d for k in W):continue
 ss={s['type']:s for s in f['streams']}
 kw=ss.get('KeyWords') or ss.get('KeyWords__ZLB'); cfg=ss.get('CMgrHdr2')
 try:
  names,labels=keyword(kw)
  active,=[r[4] for r in headers(cfg['data'],c)[0] if r[3]]
 except BAD:continue
 ann=pmi(ss.get('PMISemanticDataDB'))
 for s in f['streams']:
  b,i=s['data'],s['id']
  mid=CONFIG.fullmatch(s['name'])
  if mid is None or W and not W.get((d,i)):continue
  try:
   tag=features_tag(b)
   N=list(parameters(b,tag,c))
   F=sorted((p,k,n) for p,_,k,n in candidates(b,tag) if (k,n) in names)
  except BAD:continue
  for (p,_,a,name),(z,*_) in zip(N,N[1:]):
   if z-a<=500 or W and (a,z) not in W[d,i]:continue
   C['testedLongParameters']+=1
   E=[]
   scope=next(((j,k,n) for j,k,n in reversed(F) if j<p),None)
   for hit in L.finditer(b,a,z):
    first=hit.start()
    data=strings(b,first)
    if data is None or data[-1]>=z:continue
    H=first-WIDTH[c]-2
    if H>=a and short(b,H):C['archiveHandleAtUsualWidth']+=1
    for late in (282,310):
     t=data[-1]+late; x=t+10
     if x+314>z:continue
     C['candidateGroup']+=1
     C['shortCandidateTag']+=short(b,t)
     C['ordinaryWords']+=b[t+2:x]==WORDS
     if b[x+70:x+142]!=IDENTITY:continue
     C['identityAndStrings']+=1
     required=[198,202,206,210,306,310]
     if c>=9000:required.append(326)
     if c>=11000:required.append(370)
     if x+required[-1]+4>z or any(b[x+s:x+s+4]!=WIDE_EMPTY for s in required):continue
     cb,cc=D.unpack_from(b,x+20)[0],D.unpack_from(b,x+36)[0]
     raw=b[x+20:x+28]==b[x+36:x+44]
     C['favoriteProofs']+=1
     C['ordinaryWordsAfterIdentity']+=b[t+2:x]==WORDS
     C['shortAfterIdentity']+=short(b,t)
     C['alreadyCheckedTail']+=x in K[d,i]
     C['copiesEqual']+=raw
     C['shiftedShape']+=sum(b[x+70+j:x+142+j]==IDENTITY for j in (-2,2))
     versus=[j for j in (0,4) if math.isfinite(cb) and cb and D.unpack_from(b,a+j)[0]==cb]
     C['sameAsNamedParameter']+=bool(versus)
     if scope and int(mid[1])==active:
      own=scope[-1]
      v={val for kind,val in ann.get(name+'@'+own,[]) if math.isfinite(val) and abs(val)>1e-12}
      if len(v)==1:
       C['hasSameNamePMIValue']+=1
       q=next(iter(v))
       C['favoriteEqualsPMI']+=cb==q
       C['scalarEqualsPMI']+=any(D.unpack_from(b,a+j)[0]==q for j in (0,4))
     frame=[]
     for n in range(65):
      body=H-4*n-FIXED[c]
      if body<a+8 or not short(b,body-2) or u32(b,body+151)!=n:continue
      try:check=bounds(b,body,c)
      except BAD:continue
      if check==(H,n):frame.append([body,n])
     C['oneDisplayFrame']+=len(frame)==1
     Q[c,late,first-a]+=1
     E.append([first,data[-1],H,t,x,required,raw,versus,frame,x in K[d,i],b[t+2:x]==WORDS,short(b,t)])
   if E:R.append([d,i,c,p,a,z,scope and scope[1],E])
print(json.dumps(dict(counts=C,forms=[[*k,n] for k,n in Q.most_common(30)],rows=sorted(R)),indent=2,sort_keys=True))
