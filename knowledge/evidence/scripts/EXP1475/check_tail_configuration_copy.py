import base64, collections as C, hashlib, json, struct, sys
from pathlib import Path
sys.path.insert(0,'research/knowledge/evidence/scripts/EXP210')
from header_logs import read
ref={x[0]:x for x in json.load(open('../older-name-test/header-scope.json'))['rows']}
counts=C.defaultdict(C.Counter); out=[]
for line in sys.stdin:
 f=json.loads(line);h,g,c,s=f['h'],f['group'],f['code'],f.get('stamps')
 if not s or not s[0] or not s[2] or h not in ref:continue
 def frame(t):
  if not t:return None
  b=base64.b64decode(t)
  try:e,*_=read(b,c)
  except (AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error):return None
  a=[j for j in range(e,min(len(b)-15,e+512)) if struct.unpack_from('<I',b,j)[0]==s[2] and struct.unpack_from('<I',b,j+12)[0]==s[0]]
  return (b,e,a[0]) if len(a)==1 else None
 u=frame(f.get('head'))
 if u is None:continue
 v=u[0][u[2]+16:]
 alt=[]; exact=[]
 for i,t in f['models']:
  q=frame(t)
  if q is None:continue
  w=q[0][q[2]+16:]
  eq=v==w
  pref=next((j for j,(a,b) in enumerate(zip(v,w)) if a!=b),min(len(v),len(w)))
  alt.append([i,q[2]+16,len(w),eq,pref])
  if eq:exact.append(i)
 mode=(len(f['models'])>1,len(ref[h][10])>0)
 k=counts[g]; k['headWithPair']+=1
 k['atLeastOnePairedModel']+=bool(alt)
 k['wholeTailExact']+=bool(exact)
 k['wholeTailOnlyNotHeader']+=bool(exact) and not mode[1]
 k['multipleModelsWithPairs']+=len(alt)>1
 k['multipleModelsMatchingTail']+=len(exact)>1
 if len(f['models'])>1:k['noPairedSibling']+=len(alt)==1
 out.append([h,g,c,ref[h][3],u[2]+16,len(v),ref[h][10],alt,exact])
print(json.dumps({'counts':counts,'rows':sorted(out)},separators=(',',':'),sort_keys=True))

