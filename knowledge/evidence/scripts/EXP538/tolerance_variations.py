"""EXP-538. Compare tolerance mode and variation values with PMI."""
from collections import Counter,defaultdict
from pathlib import Path
import json,lzma,math,re,struct,sys
P=Path(__file__).resolve().parents[1];sys.path[:0]=[str(P/f'EXP{n}') for n in (183,195)]
from arrays import inputs,u16
from parameters import database,features_tag,candidates,headers,CONFIG
from manager import string
from bisect import bisect_right
E=(AssertionError,IndexError,UnicodeError,ValueError,struct.error,KeyError,AttributeError)
def report(root,maps,source):
 W=defaultdict(list)
 for d,i,c,a,z,p,ds,_ in json.loads(lzma.decompress(source.read_bytes())):
  for _,_,rr in ds:
   for row in rr:
    if row[-1]:W[d,i].append((a,row))
 C=Counter(); mode=Counter()
 for f in inputs(root,maps):
  d,c=f['sha'][:8],f['version']
  s={t['type']:t for t in f['streams']}
  PMI=s.get('PMISemanticDataDB')
  Cfg=s.get('CMgrHdr2')
  idx=defaultdict(list)
  active=None
  if Cfg:
   try:active,=[r[4] for r in headers(Cfg['data'],c)[0] if r[3]]
   except E:pass
  if PMI:
   try:
    for row in database(PMI,Counter())[0].values():
     if b'cadText' in row and len(row[b'dimItems'])==1:
      idx[row[b'cadText'].decode()].append(row[b'dimItems'][0])
   except E:pass
  for s in f['streams']:
   i,b=s['id'],s['data']
   if not (tasks:=W.get((d,i))):continue
   try: ns=list(candidates(b,features_tag(b)))
   except E:continue
   starts=[r[1] for r in ns]
   m=CONFIG.fullmatch(s['name'])
   ac=active is not None and m is not None and int(m[1])==active
   for sk,r in tasks:
    C['seen']+=1
    C['active']+=ac
    r0,start,v,o,p,end,kind,typ,n,flag,form,hs,w=r
    _,tb,te,_=w
    typ0,=struct.unpack_from('<I',b,tb)
    upper,lower=struct.unpack_from('<dd',b,tb+8)
    mode[typ0,upper==0,lower==0,upper==-lower]+=1
    near=bisect_right(starts,sk)-1
    if near<0 or not ac:continue
    obj=ns[near][3]
    try:
     h=b.rfind(bytes.fromhex('fffeff'),start,v)
     if h<start:continue
     _,name=string(b,h)
    except E:continue
    hits=idx.get(name+'@'+obj,[])
    if not hits:
     # The parameter string precedes the tail's own empty CString.
     seen=[]
     for ma in re.finditer(bytes.fromhex('fffeff'),b[start:v]):
      try:_,n0=string(b,start+ma.start())
      except E:continue
      if n0 and n0 not in seen:seen.append(n0)
     hits=[z for n0 in seen for z in idx.get(n0+'@'+obj,[])]
    C['labelMatches']+=bool(hits)
    for hs0 in hits:
     x=struct.unpack_from('<d',b,v)[0]
     if hs0.get(b'value')!=x:
      C['scalarDifferent']+=1; continue
     C['sameExactScalar']+=1
     hi,lo=hs0.get(b'maxVariation'),hs0.get(b'minVariation')
     if hi is None or lo is None:continue
     C['variationComparable']+=1
     C['parsedModeMatches']+=typ0==hs0.get(b'tolType')
     C['oldNonzeroVariance']+=bool(upper or lower)
     C['pmiNonzeroVariance']+=bool(hi or lo)
     eps=1e-12
     equal=lambda a,b: math.isclose(a,b,abs_tol=eps,rel_tol=0)
     ok=equal(hi,upper) and equal(lo,lower)
     C['storedDirection']+=ok
     C['swappedDirection']+=equal(hi,lower) and equal(lo,upper)
     C['oppositeLowerDirection']+=equal(hi,upper) and equal(lo,-lower)
     C['nonzeroStoredDirection']+=ok and bool(hi or lo)
     C['nonzeroSwappedDirection']+=equal(hi,lower) and equal(lo,upper) and bool(hi or lo)
     C['nonzeroOppositeLowerDirection']+=equal(hi,upper) and equal(lo,-lower) and bool(hi or lo)
     su,sl=struct.unpack_from('<dd',b,tb+10)
     C['nonzeroShiftedMatch']+=equal(hi,su) and equal(lo,sl) and bool(hi or lo)
 print(json.dumps(dict(counts=C,mode=[[*k,n] for k,n in sorted(mode.items())]),indent=2,sort_keys=True))
if __name__=='__main__':report(*map(Path,sys.argv[1:]))
