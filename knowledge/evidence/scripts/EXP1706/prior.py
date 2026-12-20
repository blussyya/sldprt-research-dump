from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

p=json.loads(Path(sys.argv[1]).read_text())
prior=defaultdict(list)
for r in json.load(sys.stdin):
    digest=r.get('inputDigest')
    if digest:
        prior[r['h'],digest].append(r)
summary=Counter()
rows=[]
for f in p['frames']:
    for r in f['rows']:
        if not r.get('wholeAdmittedIntervalRepresented'):
            continue
        found=prior[f['h'],r['priorInputDigest']]
        summary['sameExpandedDomainInEXP1552']+=bool(found)
        if r['status']!='exact finite rational B-curve cut':
            continue
        good=[q for q in found if q.get('edgeVertexDistanceSquared')==[[0,1],[0,1]]
              and q.get('wrapperPointDistanceSquared')==[[0,1],[0,1]]]
        assert len(good)==1
        x,=good
        assert x['rational'] and x['interval']=='explicit stored trim' and x['spanCount']==r['spanCount']
        rows.append({'h':f['h'],'localConfig':f['config'],'stream':f['stream'],'frame':f['frame'],
                     'archivedRawEdge':r['edge'],'activeEXP1552EdgeId':x['edge'],'priorConfig':x['config'],
                     'inputDigest':r['priorInputDigest'],'exactBernsteinControlDigest':r['exactBernsteinControlDigest']})
        summary['positiveRecordsCorroboratingEXP1552']+=1
        summary['sameConfig']+=f['config']==x['config']
assert len(rows)==p['summary']['positiveRecordCount']==60
summary['distinctMatchingPriorCurves']=len({(x['h'],x['priorConfig'],x['activeEXP1552EdgeId']) for x in rows})
summary['newFiniteSegmentSignatures']=0
print(json.dumps({'summary':summary,'rows':rows},sort_keys=True,separators=(',',':')))
