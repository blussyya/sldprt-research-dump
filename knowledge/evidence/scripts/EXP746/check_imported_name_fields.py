from collections import Counter, defaultdict
import json
from pathlib import Path
from struct import unpack_from
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P / f'EXP{n}') for n in (183,203,268)]
from arrays import inputs
from feature_nodes import body, candidates, features_tag, history, xml
from topology_naming_rows import indexed_seconds

want=defaultdict(list)
for q in json.loads(Path(sys.argv[3]).read_text())['rows']:
    want[q[0],q[1]].append(q)
count=Counter()
output=[]
fields=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    if not any(k[0]==d for k in want):
        continue
    ss={s['type']:s for s in f['streams']}
    ss_kw=ss.get('KeyWords') or ss.get('KeyWords__ZLB')
    index={(int(x.get('id')),x.get('Name')) for x in xml(ss_kw) if x.get('id') and x.get('Name')}
    releases={k for k,_ in history(ss['History'])[0]}
    for s in f['streams']:
        i,b=s['id'],s['data']
        if (d,i) not in want:
            continue
        ns=sorted((p,z,k) for p,z,k,n in candidates(b,features_tag(b)) if (k,n) in index)
        clocks=indexed_seconds(b,c,index)
        for _,_,_,source,a,z,N,order,records in want.pop((d,i)):
            j=max(j for j,(p,_,_) in enumerate(ns) if p<a)
            start,p,owner=ns[j]
            data,error=body(b,p,ns[j+1][0] if j+1<len(ns) else len(b),c)
            if not data:
                raise ValueError(error)
            first,_,latest=unpack_from('<III',b,data[1]+21)
            evidence=[]
            for begin,g,face,release,loops,shorts,words in records:
                release_at=g-14
                assert begin<=release_at<g and unpack_from('<I',b,release_at)[0]==release
                count['releaseMatchesCreation']+=release==first
                count['releaseMatchesLastChange']+=release==latest
                count['releaseMatchesSaveHistory']+=release in releases
                count['releaseDiffersFromFile']+=release!=c
                assert release==first==latest and release in releases
                fields.append([d,i,release_at,release_at+4,'importedFace.featureReleaseU32'])
                if c==16000:
                    ca,q,n,raw=shorts
                    assert ca<q and q+2*n==g-24 and len(raw)==n-1
                    assert list(unpack_from(f'<{n}H',b,q))==[0,*raw]
                    assert unpack_from('<I',b,ca)[0]==n
                    fields.extend([[d,i,ca,ca+4,'importedFace.nameListCountU32'],
                                   [d,i,q,q+2,'importedFace.nameListFirstZeroWord']])
                    count['allFinsPlusOne']+=sum(bool(x) for x in raw)==sum(loops)+1
                    count['singleLoopPlusOne']+=sum(bool(x) for x in raw)-1 in loops
                else:
                    assert len(words)==3
                    candidate_set={row[4] for row in words}
                    assert len(candidate_set)==3
                    for shift in (-2,2):
                        count['shiftedCompleteOrdinalSets']+=candidate_set=={unpack_from('<I',b,x[0]+16+shift)[0] for x in words}
                    for at,slot,feature,second,ordinal,target in words:
                        assert unpack_from('<HIII',b,at+6)==(slot,feature,second,ordinal)
                        assert feature==owner
                        count['siblingFeatureIdJoins']+=1
                        count['siblingIndexedSecondJoins']+=second in clocks.get(owner,())
                        fields.append([d,i,at+16,at+20,'importedFace.relatedNativeFaceOrdinal'])
                evidence.append([begin,g,face,release,loops,shorts,words])
            output.append([d,i,c,source,a,z,N,owner,start,first,latest,evidence])
assert not want
print(json.dumps(dict(counts=count,rows=sorted(output),fields=sorted(fields)),indent=2,sort_keys=True))
