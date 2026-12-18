from collections import Counter,defaultdict
import gzip,json
from pathlib import Path
import re,sys

P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'EXP183'))
from arrays import inputs
seen={}
for path in sys.argv[3:5]:
 for d,i,c,a,z,ni,o in json.loads(Path(path).read_text())['rows']:
    assert (d,i,a) not in seen
    seen[d,i,a]=o[4]
raw=json.load(gzip.open(sys.argv[5]))
W=defaultdict(list)
for row in raw:
    d,i,section,stage,*_ = row
    if stage is not None:
        W[d].append(row)
J=defaultdict(set)
features={}
C=Counter()
guid=re.compile(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}')
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d=f['sha'][:8]
    if d not in W:
        continue
    S={r['id']:r for r in f['streams']}
    for r in W[d]:
        ni,section,stage,af,zf,field,attr,definition,name,role,ptr,node,visual,refs,body=r[1:]
        N=S[ni]
        for si,at in refs:
            F=S[si]
            if F['type']!='Config-N-ResolvedFeatures':
                continue
            code=re.search(r'(Config-\d+)-',F['name'])
            assert code
            b=F['data']
            if b[at:at+4]!=b'\xff\xfe\xff\x24' or not guid.fullmatch(b[at+4:at+76].decode('utf-16-le')):
                C['skippedOtherWidth']+=1
                continue
            if not re.search(r'(?:^|/)'+code[1]+r'-(?:Partition|GhostPartition)$',N['name']):
                C['differentConfigurationOrStream']+=1
                continue
            K=(d,si,at)
            features[K]=f['version']
            C['nativeGhostOccurrences']+=N['name'].endswith('-GhostPartition')
            C['sameConfigHistoricalAttribute']+=1
            C['alsoKnownDirect']+=K in seen
            C['directRoleAgrees']+=seen.get(K)==role
            J[K].add((ni,section,stage,af,zf,role,ptr,node or 0,body,field,attr))
out=[]
for (d,i,a),V in sorted(J.items()):
    K=(d,i,a)
    C['uniqueGuidOffsets']+=1
    if K in seen:
        continue
    C['newHistoricalGuidOffsets']+=1
    keys={(r[0],r[5],r[6],r[7],r[8]) for r in V}
    C['consistentOwner']+=len(keys)==1
    C['uniqueStage']+=len({(r[0],r[2]) for r in V})==1
    C['distinctHistoricalRoles']+=len({r[5] for r in V})>1
    if len(keys)!=1:
        continue
    nia,role,ptr,node,body=keys.pop()
    C['faceOwner' if role==14 else 'bodyOwner']+=1
    out.append([d,i,features[K],a,a+76,nia,role,ptr,node,body,sorted(V)])
print(json.dumps(dict(counts=C,rows=out),indent=2,sort_keys=True))
