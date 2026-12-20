"""Rejoin prior negative roles by exact numeric header and physical tail."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

past=Path(sys.argv[1])
older=json.loads(lzma.decompress(b''.join(p.read_bytes() for p in sorted(past.glob('proof.part??.xz')))))
prior={(r['h'],r['cfg'],r['stampEnd'],r['length']+r['stampEnd']):r for r in older['rows'] if r['mode']=='original'}
cases=[]; by=defaultdict(Counter)
for r in json.load(sys.stdin):
    p=prior[r['h'],r['headerId'],r['after'],r['end']]
    assert r['code']==p['code'] and r['archiveScope']==p['current']==r['active']
    assert r['kind']==('Header2' if p['kind']=='Header2' else 'Config-N-ModelHeader')
    summary=by[r['kind']]
    summary['rows']+=1
    summary['bytes']+=r['end']-r['after']
    summary['peers']+=len(r['peers'])
    summary['exactPeers']+=sum(v[-1] for v in r['peers'])
    summary['noQualifiedPeer']+=not r['peers']
    summary['siblingPeers']+=sum(v[0]>=0 and v[0]!=r['active'] for v in r['peers'])
    time=p.get('time')
    fields=('anyLog','latestLog','ownFileCreation','ownModelStamp','shiftOwnCreation','logsAvailable')
    if time:
        for k in fields:summary[k]+=time[k]
    bounds=p.get('beforeBounds')
    cmp=None
    if bounds:
        off,word,actual=bounds
        assert off in (36,38) and word==1
        cmp={'relativeOffset':off,'nativeCountMatches':actual==word,'retainedBodiesZero':actual==0,
             'retainedBodiesMoreThanOne':actual>1}
        summary['countCompared']+=1
        summary['countMatches']+=cmp['nativeCountMatches']
        summary['countZero']+=cmp['retainedBodiesZero']
        summary['countAboveOne']+=cmp['retainedBodiesMoreThanOne']
    cases.append(r|{'earlierTimePredicates':{k:time[k] for k in fields} if time else None,'earlierCountPredicates':cmp})
assert len(cases)==304
assert {(k,v['rows'],v['bytes']) for k,v in by.items()}=={('Header2',195,28952),('Config-N-ModelHeader',109,19116)}
nets=[r for r in older['rows'] if r['mode']=='net' and r['kind']=='ModelHeader' and r['cfg']!=r['current']]
assert len(nets)==1
s=nets[0]
assert s['h'].startswith('fcc559b2') and s['cfg']==0 and s['current']==1 and s['pair']==[False,False]
n={'h':s['h'],'candidate':s['cfg'],'active':s['current'],'sameTail':s['pair'][0],
   'candidateCountWordWasOne':s['beforeBounds'][1]==1}
print(json.dumps({'scope':'EXP1702 ordinary ModelStamps-word0-to-EOF outside intervals',
 'byFamily':by,'cases':cases,'independentPriorNetSibling':n,'newAtlasRanges':0},sort_keys=True,separators=(',',':')))
