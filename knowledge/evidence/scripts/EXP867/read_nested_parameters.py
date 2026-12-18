from pathlib import Path
import json,struct,re,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{k}') for k in (837,790)]
from read_versioned_split_selections import inputs,candidates,features_tag
from verify_template_radii import read_parameter
J=json.load(sys.stdin)
T={(d,i):g for d,c,i,g in J['rows']}
out=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d=f['sha']
 for s in f['streams']:
  k=d,s['id']
  if k not in T:continue
  b=s['data']
  try:B=list(candidates(b,features_tag(b)))
  except (AssertionError,struct.error,UnicodeError):continue
  for a,z,tag,n,t,count,o,A,F in T[k]:
   if len(F)!=3 or count!=3 or not o:continue
   k0,k1,owner,name=o
   next0=min((r[0] for r in B if r[0]>a),default=len(b))
   R=[]
   for m in re.finditer(rb'\xff\xfe\xff\x02D\0([123])\0',b[k1:next0]):
    p=m.start()+k1-2
    nm='D'+m[1].decode()
    try:off,dv=read_parameter(b,p,nm)
    except (AssertionError,struct.error,UnicodeError):continue
    R.append([nm,off,dv])
   out.append([d,f['version'],s['id'],a,owner,name,R])
print(json.dumps(out))
