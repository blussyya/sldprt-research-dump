from pathlib import Path
import json,lzma,sys
S=Path(sys.argv[1])
p={r['h']:r for r in json.load(lzma.open(S/'EXP2048/census.json.xz'))['rows']}
out=[]
for r in json.load(sys.stdin)['rows']:
 old=p[r['h']]
 assert r['cfgProof']==old['cfgProof'] and r['sources']==old['sources'] and r['states']==old['states']
 assert all(x['scope']['world']['root']==0 and not x['scope']['bodies'] for x in r['sources'])
 assert all(t['guarded'] and all(not x['scope']['bodies'] for x in t['steps']) for t in r['states'])
 a=[]
 for f,k in zip(r['local'],old['local'],strict=True):
  raw=f.pop('rawAttributes');assert f==k
  assert f['scope']['world'] is None and len(f['scope']['bodies'])==1
  q=f['scope']['bodies'][0];assert q['ownerComplete'] and not q['worldMember']
  for key,field in [('ATOM_ID_2001','atom'),('BODY_IN_LIGHTWEIGHT_PERM','member'),('LAST_BODY_MODIFYING_FEATURE_ID','modifier')]:
   assert [v for i,n,p,v in raw if n==key]==([] if q[field] is None else [q[field]])
  a.append([f['at'],f['end'],f['digest'],q,raw])
 out.append(dict(h=r['h'],code=r['code'],cfg=r['cfg'],header=r['cfgProof'],primary=[[x['section'],x['digest'],x['worldBodyNullSpan']] for x in r['sources']],historyStages=sum(len(x['steps']) for x in r['states']),local=a))
assert len(out)==2
print(json.dumps(out,sort_keys=True,separators=(',',':')))
