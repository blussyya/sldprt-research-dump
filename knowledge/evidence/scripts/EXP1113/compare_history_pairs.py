"""Verify CMgr build pairs against the same or another file's History."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

samples={p.stem:json.loads(p.read_text()) for p in map(Path,sys.argv[1:])}
catalog=defaultdict(set)
for sample in samples.values():
    for entry in sample['catalog']:
        for pair in entry['pairs']:
            if all(pair):
                catalog[tuple(pair)].add(entry['file'])

by_sample={}
results=[]
for name,sample in samples.items():
    counts=Counter()
    for r in sample['rows']:
        key=tuple(r['stored'])
        peers=catalog[key]-{r['file']}
        counts['rows']+=1
        counts['ownHistory']+=r['anyHistory']
        counts['otherHistory']+=bool(peers)
        counts['confirmedEither']+=r['anyHistory'] or bool(peers)
        counts['creationMarked']+=r['markedCreation'] is not None
        counts['matchesMarkedCreation']+=r['createdMatch']
        counts['zeroPair']+=key==(0,0)
        counts['currentSaveCode']+=r['versionMatchesCurrent']
        controls=[]
        for shift,pair,local in zip(sample['shifts'],r['candidates'],r['shiftedAny']):
            if shift==0:
                continue
            independent=bool(catalog[tuple(pair)]-{r['file']})
            counts['shiftedPair']+=local or independent
            controls.append([shift,local,independent])
        keep={k:r[k]for k in ('file','stream','code','config','order','at','copy','stored','markedCreation',
                              'first','last','anyHistory','createdMatch')}
        results.append(dict(sample=name,**keep,independentFiles=len(peers),controls=controls))
    counts['missingFiles']=len(sample['missing'])
    by_sample[name]=counts
print(json.dumps(dict(bySample=by_sample,rows=results),indent=1))
