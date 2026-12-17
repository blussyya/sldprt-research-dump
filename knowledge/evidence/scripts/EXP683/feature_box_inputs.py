import json,math,re,struct,sys
from bisect import bisect_left
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203,226,330,591)]
from arrays import inputs
from external_document_spans import declaration
from feature_nodes import candidates,features_tag,xml

LITERAL=declaration('moBBoxCenterData_c')
BAD=(AssertionError,IndexError,KeyError,TypeError,ValueError,UnicodeError,struct.error)
rows=[];counts=Counter()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 if not kw:continue
 names={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b,i=s['data'],s['id']
  if LITERAL not in b:continue
  try:ns=sorted((p,k,names[k,n]) for p,q,k,n in candidates(b,features_tag(b)) if (k,n) in names)
  except BAD:continue
  at=[r[0] for r in ns]
  for m in re.finditer(re.escape(LITERAL),b):
   p=m.end()
   try:
    assert struct.unpack_from('<I',b,p)[0]==1
    xyz=struct.unpack_from('<4d',b,p+4)
    assert all(math.isfinite(v) for v in xyz) and xyz[3]>0
    n=struct.unpack_from('<H',b,p+44)[0]
    stop=p+46+4*n
    assert n in (0,1) and b[stop:stop+4]==bytes(4)
    q=bisect_left(at,p)-1
    assert q>=0
    before,owner,kind=ns[q]
    assert p+51<=(at[q+1] if q+1<len(at) else len(b))
    tag=struct.unpack_from('<H',b,stop+4)[0]
    assert 0<tag<0x7fff
   except BAD:continue
   rows.append([d,i,c,s['name'],p,owner,kind,xyz,n,tag,before])
   counts[kind]+=1
Path(sys.argv[3]).write_text(json.dumps(sorted(rows),separators=(',',':'))+'\n')
print(dict(counts))
