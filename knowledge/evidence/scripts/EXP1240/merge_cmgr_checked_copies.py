"""Add the verified configuration header copies and parent arrays."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def request(clock,graph):
    groups=defaultdict(set)
    for r in load(clock)['rows']:
        if not (r['stampMatches'] and r['detailMatches']):
            continue
        a,z,p=r['detailStart'],r['detailEnd'],r['stampAt']
        assert a<z and p==z+4
        group=groups[r['file'][:8],r['stream'],None]
        # Keep the prior empty-string field where it was already identified.
        group.add((a,z,'cmgrHeaderCopy.detailCString',1240,('outside',)))
        group.add((p,p+4,'cmgrHeaderCopy.configurationStamp',1240,
                   ('outside','massPrefix.threeWordsUnknown')))
    for r in load(graph)['rows']:
        if r['result'] not in ('exact','contracted'):
            continue
        a,z=r['start'],r['end']
        assert r['detailedEdges'] and a+4+8*r['pairs']==z and not r['missing'] and not r['extra']
        group=groups[r['file'][:8],r['stream'],None]
        group.add((a,a+4,'cmgrParentAppendix.count',1240,('outside',)))
        group.add((a+4,z,'cmgrParentAppendix.childParentPairs',1240,('outside',)))
    return groups


def main(clock, graph, dest):
    wanted=request(clock,graph)
    base={(h,i): r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j):v for h,i,j,v in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1240]
    counts=json.loads((BASE/'EXP1239'/'counts.json').read_text())
    added,refined,kept=Counter(),Counter(),defaultdict(Counter)
    changes=[]
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        h=digest[:8]
        for i,(kind,size,_) in enumerate(streams):
            key=h,i,None
            q=wanted.pop(key,None)
            if not q:
                continue
            assert kind=='CMgr'
            current=base.pop((h,i))
            for stage in prior:
                if patch:=stage.pop(key,None):
                    current=merge(current,patch,size)
            patch=plan(current,sorted(q),kept)
            if patch:
                changes.append([*key,patch])
            for a,z,new,_,old in patch:
                assert not labelled_unknown(new)
                if old=='outside':
                    added[new]+=z-a
                else:
                    assert old=='massPrefix.threeWordsUnknown'
                    refined[new]+=z-a
    assert not wanted and not base and not any(prior)
    assert added['cmgrHeaderCopy.detailCString']==1118
    assert added['cmgrHeaderCopy.configurationStamp']==1008
    assert sum(n for k,n in added.items() if k.startswith('cmgrParentAppendix.'))==8032
    assert sum(refined.values())==104
    new,known=sum(added.values()),sum(refined.values())
    counts.update(newExtractedBytes=new,refinedExtractedBytes=known,explicitUnknownChange=-known,
                  byLabel=added,refinedByLabel=refined,affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(dest,sorted(changes)))
    counts['remainingBytes']['extracted']-=new
    counts['remainingCMgr']-=new
    counts['extractedExplicitUnknown']-=known
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
