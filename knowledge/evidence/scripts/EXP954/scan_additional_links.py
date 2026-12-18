import json, pathlib, re, struct, sys
P=pathlib.Path
sys.path.insert(0,str(P(__file__).resolve().parents[1]/'EXP170'))
from names import inputs
root,maps,report=map(P,sys.argv[1:])
J={}
for q in json.loads(report.read_text()):
 J.setdefault(q['file'],[]).append(q)
out=[]
seen=set()
for f in inputs(root,maps):
 h=f['sha']
 if h in seen or h not in J:continue
 seen.add(h)
 for q in J[h]:
  b=f['streams'][q['stream']]['data']; offset=q['position']
  B=[]
  for seed,sample,unique,order,ow,sw in q['native']['bySeed']:
   A=[]
   for stamp in sw:
    m=struct.pack('<HHII',q['tag'],q['doc'],seed,stamp)
    A.extend(a.start() for a in re.finditer(re.escape(m),b[offset:offset+512]))
   B.append(dict(seed=seed,offsets=sorted(set(A)),initial=q['seed']==seed))
  q['links']=B
  out.append(q)
print(json.dumps(sorted(out,key=lambda t:(t['file'],t['stream'],t['position'])),indent=2))
