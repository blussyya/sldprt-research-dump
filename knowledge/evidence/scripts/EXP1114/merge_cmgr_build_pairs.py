"""Add the independently matched CMgr release and build-day bytes."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1111'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def main(delta,evidence,original):
    report=json.loads(lzma.decompress(evidence.read_bytes()))
    assert original in report['bySample']
    proposals=defaultdict(set)
    for r in report['rows']:
        if r['sample']!=original or not (r['anyHistory']or r['independentFiles']):
            continue
        version,day=r['stored']
        assert 0<version<65536 and 0<day<2**24
        assert not any(own or other for _,own,other in r['controls'])
        a=r['at']
        key=r['file'][:8],r['stream'],None
        proposals[key].update(((a+25,a+27,'cmgrBuild.releaseCode',1114,('outside',)),
                               (a+37,a+40,'cmgrBuild.yearAndDay',1114,('outside',))))
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if j is None} for n in A.ATLAS_DELTAS]
    ledger={(d,i):v for d,i,v in read(186,'ledger')}
    conflicts=defaultdict(Counter)
    added=Counter()
    output=[]
    for h,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,size,_) in enumerate(streams):
            key=h[:8],i,None
            if not (request:=proposals.pop(key,None)):
                continue
            assert kind=='CMgr'
            bounds=ledger[key[:2]]
            for p in prior:
                if chunk:=p.get(key):
                    bounds=merge(bounds,chunk,size)
            selected=plan(bounds,request,conflicts)
            if selected:
                output.append([*key,selected])
                for a,z,label,_,old in selected:
                    assert old=='outside'
                    added[label]+=z-a
    assert not proposals
    counts=json.loads((BASE/'EXP1111'/'counts.json').read_text())
    size=sum(added.values())
    counts.update(newExtractedBytes=size,refinedExtractedBytes=0,byLabel=added,refinedByLabel={},
                  conflicts=conflicts,deltaSHA256=write(delta,sorted(output)))
    counts['remainingBytes']['extracted']-=size
    counts['remainingCMgr']-=size
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
