"""EXP-834. Count held-out ring witnesses without publishing fixture coordinates."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

T=1e-9


def main(candidates,results,counts,dest):
    K=json.loads(candidates.read_bytes())
    G=defaultdict(list)
    for t in results.read_text().splitlines():
        q=json.loads(t)
        G[q['file'],q['stream'],q['frame']].append(q)
    assert K['files']==1000 and len(K['candidates'])==470 and len(G)==235
    assert sum(n for c,n in K['stats'])==689
    N=Counter()
    versions=defaultdict(Counter)
    compact=[]
    states={}
    for group,R in sorted(G.items()):
        A,B=sorted(R,key=lambda p:p['axis'])
        assert [A['axis'],B['axis']]==[0,1] and A['save']==B['save']
        assert A['indexed']==B['indexed'] and A['status']==B['status']
        count=versions[A['save']]
        count['candidates']+=1
        allMatches=[p for p in R if p['matching']]
        supp=[p for p in R if p['supportStates']]
        assert len(allMatches)<=1
        assert all(not any(p['controls']) for p in R)
        assert not A['status'].get('error') and not A['status']['replayErrors']
        states[group[:2]]=A['status']
        status='sourceOutOfScope'
        proof={}
        if A['indexed']:
            count['indexedSketch']+=1
            if allMatches:
                q,=allMatches
                assert q['axis']==1 and supp==allMatches and q['sketchId'] is not None
                count['originRing']+=1
                assert all(p['metres']<=T for p in q['matching'])
                anchors={tuple(p['key'][3]) for p in q['matching']}
                assert len(anchors)==1
                spans=[p['key'][4] for p in q['matching']]
                lo=min(y[1] for w in spans for y in w)
                hi=max(y[1] for w in spans for y in w)
                assert lo>=-T and hi<=q['length']+T
                full=abs(hi-q['length'])<=T
                count['fullExtent' if full else 'shortExtent']+=1
                km=max(p['metres'] for p in q['matching'])
                proof=dict(axis=1,fullExtent=full,originRing=list(next(iter(anchors))),
                           witnesses=len(q['matching']),maxMetres=km,
                           nativeStates=sorted({i for y in q['matching'] for i in y['states']},key=str))
                N['multipleFaceOrOwnerWitnesses']+=len(q['matching'])>1
                N['zeroPrimaryKeys']+=not any(q['keys'])
                status='originRing'
            elif supp:
                assert all(q['sketchId'] is not None for q in supp)
                count['supportWithoutOriginRing']+=1
                N['supportOnlyBothAxes']+=len(supp)==2
                proof=dict(axes=[q['axis'] for q in supp],
                           nativeStates=[sorted(q['supportStates'],key=str) for q in supp])
                status='supportWithoutOriginRing'
            else:
                count['noMatchingSupport']+=1
                status='noMatchingSupport'
        else:
            assert not allMatches and not supp
            count['sourceOutOfScope']+=1
        compact.append(dict(file=group[0],stream=group[1],frame=group[2],save=A['save'],
                            sketch=A['sketchId'],status=status,**proof))
    totals=sum(versions.values(),Counter())
    assert dict(totals)==dict(candidates=235,indexedSketch=234,originRing=211,fullExtent=168,shortExtent=43,
                             supportWithoutOriginRing=10,noMatchingSupport=13,sourceOutOfScope=1)
    assert N['multipleFaceOrOwnerWitnesses']==161 and N['zeroPrimaryKeys']==11
    assert N['supportOnlyBothAxes']==1
    assert sum(p['analytic'] for p in states.values())==1485
    result=dict(parts=len({r['file'] for r in compact}),streams=len(states),
                nativeStates=sum(p['analytic'] for p in states.values()),sourceFrames=len(K['candidates'])//2,
                sampleFiles=K['files'],checkedFrames=sum(n for c,n in K['stats']),counts=totals,
                versionCounts=versions,additionalChecks=N,
                maxMetres=max(p['maxMetres'] for p in compact if p['status']=='originRing'),
                shiftedOriginRingMatches=0,dualAxisOriginRingMatches=0)
    counts.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    dest.write_bytes(lzma.compress((json.dumps(compact,separators=(',',':'),sort_keys=True)+'\n').encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
