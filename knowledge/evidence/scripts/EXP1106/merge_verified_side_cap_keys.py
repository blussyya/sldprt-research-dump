"""Refine side and cap keys only where geometry distinguishes the field."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1102'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write

ALLOW=('outside','copiedNamingFrame.leafWordUnknown','preloadedCapName.word5Unknown',
       'preloadedSideName.word5Unknown','topologyReferenceFooter.firstWordUnknown')
T=1e-9


def data(p):
    return json.loads(lzma.decompress(p.read_bytes()))


def key(r):
    return r['file'][:8],r['stream'],r['at']


def main(delta,sides,rotated,caps):
    requests={}
    for r in data(sides):
        if len(r['primary'])==1 and r['p']['faces'] and not r['s']['faces']:
            requests[key(r)]='preloadedSideName.primarySketchKey'
    for v in data(rotated)['rows']:
        r=v['record']
        if len(r['primary'])!=1:
            continue
        old,=[x for x in v['choices'] if x[:3]==[0,1,1]]
        half,=[x for x in v['choices'] if x[:3]==[0,-1,-1]]
        if not old[3]['faces'] and half[3]['faces'] and not half[4]['faces']:
            requests[key(r)]='preloadedSideName.primarySketchKey'
    caprows=data(caps)
    paired=defaultdict(dict)
    for r in caprows:
        for match in r['checks']:
            if match['height'] is None:
                continue
            group=r['file'],r['stream'],r['owner'],tuple(match['stage']),match['body']
            paired[group].setdefault(r['selector'],[]).append((abs(match['height']),r))
    for groups in paired.values():
        if set(groups)!={0,1}:
            continue
        left,right=groups[0],groups[1]
        if not max(h for h,r in left)+T<min(h for h,r in right):
            continue
        for h,r in left+right:
            requests[key(r)]='preloadedCapName.pairedPlaneSelector'
    patches=defaultdict(set)
    for (d,i,a),label in requests.items():
        patches[d,i,None].add((a+16,a+20,label,1106,ALLOW))
    prev=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if j is None}for n in A.ATLAS_DELTAS]
    ledger={(d,i):v for d,i,v in read(186,'ledger')}
    conflicts=defaultdict(Counter)
    added,refined=Counter(),Counter()
    explicit_change=0
    output=[]
    for h,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(family,size,_) in enumerate(streams):
            address=h[:8],i,None
            if not (request:=patches.pop(address,None)):
                continue
            assert family=='Config-N-ResolvedFeatures'
            bounds=ledger[address[:2]]
            for p in prev:
                if chunk:=p.get(address):
                    bounds=merge(bounds,chunk,size)
            selected=plan(bounds,request,conflicts)
            if not selected:
                continue
            output.append([*address,selected])
            for a,z,label,_,old in selected:
                n=z-a
                if old=='outside':
                    added[label]+=n
                else:
                    assert A.labelled_unknown(old)
                    refined[label]+=n
                explicit_change+=n*(A.labelled_unknown(label)-A.labelled_unknown(old))
    assert not patches
    counts=json.loads((BASE/'EXP1102'/'counts.json').read_text())
    size=sum(added.values())
    counts.update(newExtractedBytes=size,refinedExtractedBytes=sum(refined.values()),byLabel=added,
                  refinedByLabel=refined,conflicts=conflicts,deltaSHA256=write(delta,sorted(output)))
    counts['remainingBytes']['extracted']-=size
    counts['remainingResolvedFeatures']-=size
    counts['extractedExplicitUnknown']+=explicit_change
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
