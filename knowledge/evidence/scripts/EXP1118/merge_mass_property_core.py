"""Map native-checked mass fields and exact unassigned property copies."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',BASE/'EXP1114'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write

FIELDS=('centroidX','centroidY','centroidZ','volume','area','massNormalization',
        'inertiaXX','inertiaYY','inertiaZZ','inertiaXY','inertiaXZ','inertiaYZ')


def data(p):
    return json.loads(lzma.decompress(p.read_bytes()))


def measured(r):
    return ('centroidResidual'in r and r['centroidResidual']<=1e-9 and r['volumeRelative']<=1e-9
            and r['areaRelative']<=1e-9 and all(not x['significant']or x['relative']<=1e-8
                                                for x in r['normalizedTensor']))


def main(delta,candidates,native):
    V={(r['file'],r['config'],r['at']):r for r in data(native)}
    patch=defaultdict(set)
    for r in data(candidates)['rows']:
        h,a,i=r['file'][:8],r['at'],r['stream']
        s=V[r['file'],r['config'],a]
        exact=measured(s)
        copied=r['copyAt']>=0
        assert s['copy']==copied
        T=[(i,a)]
        if copied:
            T.append((r['copyStream'],r['copyAt']))
        for stream,p in T:
            key=h,stream,None
            if exact:
                for j,label in enumerate(FIELDS):
                    a0=p+8*j
                    patch[key].add((a0,a0+8,'massRecord.'+label,1118,('outside',)))
            if copied:
                a0=p+(96 if exact else 0)
                patch[key].add((a0,p+248,'massRecord.copiedFieldsUnknown',1118,('outside',)))
    prev=[{(d,i,j):v for d,i,j,v in checked(n,'delta')if j is None} for n in A.ATLAS_DELTAS]
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    conflicts=defaultdict(Counter)
    added=Counter()
    family=Counter()
    output=[]
    for h,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,size,_) in enumerate(streams):
            key=h[:8],i,None
            if not (request:=patch.pop(key,None)):
                continue
            assert kind in ('Config-N','CMgr')
            bounds=ledger[key[:2]]
            for p in prev:
                if chunk:=p.get(key):
                    bounds=merge(bounds,chunk,size)
            selected=plan(bounds,request,conflicts)
            if selected:
                output.append([*key,selected])
                for a,b,label,_,old in selected:
                    assert old=='outside'
                    added[label]+=b-a
                    family[kind]+=b-a
    assert not patch
    counts=json.loads((BASE/'EXP1114'/'counts.json').read_text())
    total=sum(added.values())
    counts.update(newExtractedBytes=total,refinedExtractedBytes=0,byLabel=added,refinedByLabel={},
                  byStream=family,conflicts=conflicts,deltaSHA256=write(delta,sorted(output)))
    counts['remainingBytes']['extracted']-=total
    counts['remainingCMgr']-=family['CMgr']
    counts['remainingConfigN']-=family['Config-N']
    counts['extractedExplicitUnknown']+=sum(n for label,n in added.items()if A.labelled_unknown(label))
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
