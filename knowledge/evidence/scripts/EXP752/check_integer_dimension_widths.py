from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path
from struct import unpack_from
import json,sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,191,195,203,564)]
from arrays import inputs
from feature_nodes import candidates,features_tag
from parameters import keyword,short
from parameter_handle_bodies import pmi
from manager import headers

def decl(s):
 b=s.encode()
 return bytes.fromhex('ffff0100')+len(b).to_bytes(2,'little')+b

DIM=decl('moNumberDim_c')
PARAM=decl('moIntegerParameter_c')
C=Counter();rows=[];fields=[];by=defaultdict(Counter)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 ss={s['type']:s for s in f['streams']}
 k=ss.get('KeyWords') or ss.get('KeyWords__ZLB')
 if not k:continue
 names,labels=keyword(k)
 try: active,=[v[4] for v in headers(ss['CMgrHdr2']['data'],c)[0] if v[3]]
 except (AssertionError,KeyError,IndexError,ValueError):
  active=None
 M=pmi(ss.get('PMISemanticDataDB'))
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data'];i=s['id']
  cfg=int(s['name'].split('Config-',1)[1].split('-',1)[0])
  scope='unknown' if active is None else ('active' if cfg==active else 'other')
  if DIM not in b:continue
  try:
   h=features_tag(b)
   Q={a:(a,z,v,n) for a,z,v,n in short(b,h,c)}
   N=sorted((p,k,n) for p,z,k,n in candidates(b,h) if (k,n) in names)
  except (AssertionError,IndexError,ValueError,UnicodeError):
   continue
  A=[q[0] for q in N]
  start=0
  while (p:=b.find(DIM,start))>=0:
   start=p+len(DIM)
   x=start+4
   if not b.startswith(PARAM,x):
    C['integerClassAtDifferentOffset']+=1
    continue
   C['literalPair']+=1
   if x+len(PARAM) not in Q:
    C['shortNodeUnread']+=1
    continue
   a,z,at,n=Q[x+len(PARAM)]
   base=unpack_from('<I',b,at)[0]
   old=6000<=c<=9000
   offset=at+(4 if old else 0)
   value=unpack_from('<I',b,offset)[0]
   if old and base!=0:
    C['legacyPrefixNotZero']+=1
    continue
   j=bisect_right(A,p)-1
   if j<0:continue
   source=N[j]; label=n+'@'+source[2]
   k=labels.get(label,()); m=M.get(label,())
   values={int(i) for i in k if i.isdigit()}
   data={v for q,v in m if not q and isinstance(v,(int,float))}
   key=scope+('Legacy' if old else 'Direct')
   g=by[key]
   g['records']+=1
   if len(values)==1:
    expect=next(iter(values))
    g['keywordComparable']+=1
    g['keywordExact']+=value==expect
    g['baselineExact']+=base==expect
    g['alternatePlusFourExact']+=unpack_from('<I',b,at+4)[0]==expect
    g['shiftMinusTwoExact']+=unpack_from('<I',b,offset-2)[0]==expect
    g['shiftPlusTwoExact']+=unpack_from('<I',b,offset+2)[0]==expect
    if value==expect:
     fields.append([d,i,offset,offset+4,'numberDimension.integerValue'])
     if old:fields.append([d,i,at,at+4,'numberDimension.legacyZeroWordUnknown'])
   g['numericPMIComparable']+=len(data)==1
   g['exactPMIMatch']+=len(data)==1 and value==next(iter(data))
   rows.append([d,i,c,p,x,a,z,at,offset,value,source[1],scope,sorted(values),sorted(data)])

print(json.dumps(dict(counts=C,byLayout=by,rows=sorted(rows),fields=sorted(fields)),indent=2,sort_keys=True))
