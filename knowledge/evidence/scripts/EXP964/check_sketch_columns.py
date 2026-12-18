import pathlib,json,struct,sys,collections
P=pathlib.Path
sys.path[:0]=[str(P(__file__).resolve().parents[1]/f'EXP{i}') for i in (183,192,203,268)]
from arrays import arrays,u32,u16
from virtual import recover
from feature_nodes import candidates,features_tag,inputs,xml
from topology_naming_rows import indexed_seconds
root,maps,report=map(P,sys.argv[1:])
W=collections.defaultdict(list)
for r in json.loads(report.read_text()):
 if r.get('variants'):W[r['file']].append(r)
out=[]
for f in inputs(root,maps):
 Q=W.pop(f['sha'],[])
 if not Q:continue
 known={(int(e.get('id')),e.get('Name')):e.tag for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')
         for e in xml(s) if e.get('id') and e.get('Name')}
 M={}
 for q in Q:
  id=q['stream']
  s=f['streams'][id];b=s['data'];code=q['code'];r,=q['variants'];j=r['feature']
  if id not in M:
   F=[(a,z,i) for a,z,i,n in candidates(b,features_tag(b)) if (i,n) in known]
   S=indexed_seconds(b,code,set(known))
   try:
    B=list(arrays(b,code))
    V,_=recover(b,code,B)
    B+= [g[0] for g in V]
   except (AssertionError,IndexError,ValueError,struct.error):B=[]
   M[id]=F,S,B
  F,S,G=M[id];n=r['segment']
  H=[(a,F[k+1][0] if k+1<len(F) else len(b)) for k,(a,z,i) in enumerate(F) if i==j]
  A=[x for x in G if any(a<x[0]<x[1]<=b for a,b in H)]
  row=dict(file=q['file'],stream=id,code=code,reference=q['body'],role=q['className'],feature=j,segment=n,
           secondDiffs=sorted(r['stamp']-t for t in S.get(j,())),arrays=[])
  for x in A:
   ids=[u32(b,w[1]) for w in x[3]+x[4]]
   secondary=[u32(b,w[1]+4) for w in x[3]+x[4]]
   k=ids.count(n)
   pt=[]
   if k==1:
    k=ids.index(n);ref=(x[3]+x[4])[k]
    i,j=struct.unpack_from('<HH',b,ref[3])
    if i<len(x[2]) and j<len(x[2]):pt=[i,j]
   row['arrays'].append(dict(start=x[0],end=x[1],keys=ids,secondary=secondary,secondExact=secondary.count(n),exact=ids.count(n),shiftMinus1=ids.count(n-1),
                             shiftPlus1=ids.count(n+1),secondaryShiftMinus1=secondary.count(n-1),secondaryShiftPlus1=secondary.count(n+1),endpoints=pt))
  out.append(row)
assert not W
print(json.dumps(sorted(out,key=lambda r:(r['file'],r['stream'],r['reference'])),indent=2))
