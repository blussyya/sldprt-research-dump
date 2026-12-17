from pathlib import Path
import collections as C,sys,json,gzip,math,hashlib

root,lo,maps,out=map(Path,sys.argv[1:5])
assert root.is_dir() and lo.is_dir()
stage={r['id']:r for p in sorted(lo.glob('step-?.jsonl')) for r in map(json.loads,p.open())}
checks={r['id']:r for p in sorted(lo.glob('validation-?.jsonl')) for r in map(json.loads,p.open())}
byHash={r['sha']:r for r in stage.values()}
assert set(stage)==set(checks) and len(stage)==len(byHash)==1000
sums=C.Counter()
byVer=C.defaultdict(C.Counter)
codes={}
rows=[]
archive=C.Counter()
archivesByType=C.defaultdict(C.Counter)
bad=[]
for f in sorted(maps.glob('*.json.gz')):
 q=json.loads(gzip.decompress(f.read_bytes()))
 codes[q['sha']]=q['version']
 archive['files']+=1
 archive['physicalBytes']+=q['size']
 archive['oleFiles']+='ole' in q.get('container','').lower()
 for s in q['streams']:
  archive['streams']+=1
  archive['extractedBytes']+=s['n']
  archive['extractedOutside']+=s['totals'].get('outside',0)
  d=archivesByType[s['type']]
  d['extractedBytes']+=s['n']
  d['extractedOutside']+=s['totals'].get('outside',0)
  for p in s['parts']:
   archive['expandedBytes']+=p['n']
   d['expandedBytes']+=p['n']
   archive['expandedSections']+=1
   archive.setdefault('expandedSectionKinds',C.Counter())[p['kind']]+=1
   if p.get('error'):
    bad.append([q['sha'],s['id'],p['kind'],p['covered'],p['n']])
assert len(codes)==1000
for i,r in checks.items():
 st=stage[i]
 metric=lambda k: (None if r.get(k) is None else float(f"{r[k]:.8g}"))
 rows.append([i,st['sha'],codes[st['sha']],st['ok'],st.get('at'),st.get('reason'),
              st.get('schema'),st.get('faces'),bool(r.get('reference')),bool(r.get('converted')),
              r.get('valid'),r.get('solids'),r.get('faces'),r.get('vertices'),
              r.get('types', [0,1])[0]==r.get('types',[0,1])[1],
              *map(metric,('bboxErrorMm','volumeRelative','areaRelative','vertexErrorMm','faceCentreErrorMm'))])
 s=byVer[codes[st['sha']]]
 for c in (s,sums):
  c['parts']+=1
  c['nativeWroteStep']+=st['ok']
  c['referenceRead']+=r.get('reference',False)
  c['outputRead']+=r.get('converted',False)
  if not r.get('converted'):
   c['referenceValidNoOutput']+=r.get('referenceValid',False)
   continue
  c['validPair']+=r['valid']==[True,True]
  c['withSolidReference']+=r['solids'][0]>0
  c['validSameNonzeroSolidCount']+=r['valid']==[True,True] and r['solids'][0]==r['solids'][1] and r['solids'][0]>0
  good=r['valid']==[True,True] and r['solids'][0]==r['solids'][1] and r['solids'][0]>0
  for label,bbox,rel in [('strict',1e-5,1e-8),('relaxed',1e-3,1e-4)]:
   ok=good and r['bboxErrorMm']<=bbox and max(r['volumeRelative'],r['areaRelative'])<=rel
   c[label]+=ok
   c[label+'SameFaceAndVertexCounts']+=ok and r['faces'][0]==r['faces'][1] and r['vertices'][0]==r['vertices'][1]
   c[label+'AlsoAllVertexPositions']+=ok and r['vertices'][0]==r['vertices'][1] and r['vertexErrorMm'] is not None and r['vertexErrorMm']<=bbox
   c[label+'AlsoFaceTypesCenters']+=ok and r['types'][0]==r['types'][1] and r['faceCentreErrorMm'] is not None and r['faceCentreErrorMm']<=bbox
nativeFailures=C.Counter((s['at']+': '+s['reason']) for s in stage.values() if not s['ok'])
nativeBySchema=C.Counter(s['schema'] for s in stage.values() if s.get('schema'))
payload=json.dumps(sorted(rows),separators=(',',':'),sort_keys=True).encode()
out.write_bytes(gzip.compress(payload,mtime=0))
print(json.dumps(dict(rowsSHA256=hashlib.sha256(payload).hexdigest(),all=sums,savedCode=byVer,nativeFailures=nativeFailures,archives=archive,
                      archiveTypes=dict(sorted(archivesByType.items(),key=lambda p:-p[1]['extractedOutside'])[:10]),archiveReplaysWithIssues=bad,nativeBySchema=nativeBySchema),sort_keys=True,indent=2))
