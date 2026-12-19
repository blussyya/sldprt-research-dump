"""Assign the bounded word only where a complete native name agrees."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys


def main(scope,native,counts,proof):
    A=json.loads(scope.read_text())['rows']
    B=json.loads(native.read_text())['rows']
    C=defaultdict(Counter)
    F=defaultdict(set)
    T=defaultdict(Counter)
    rejected=defaultdict(Counter)
    R=[]
    key=lambda v:(v['file'],v['stream'],v['at'])
    assert [key(v)for v in A]==[key(v)for v in B]
    for a,b in zip(A,B):
        k=a['kind']
        c=C[k]
        c['bounded']+=1
        c['bodyStateAvailable']+=b['states']>0
        c['owningEvidence']+=b['owned']>0
        c['exactWord']+=bool(b['tests'][2])
        c['anyShiftAtExactWord']+=bool(b['tests'][2]) and any(m for j,m in enumerate(b['tests'])if j!=2)
        c['shiftOnly']+=not b['tests'][2] and any(m for j,m in enumerate(b['tests'])if j!=2)
        types={v['nativeType']for v in b['tests'][2]}
        face={(v['nativePartition'],v['nativeBody'],v['nativeFace'])for v in b['tests'][2]}
        why='assigned'
        if not b['states']:why='noNativeState'
        elif not b['owned']:why='noOwnerAndStamp'
        elif not types:why='noCompleteOneWordName'
        elif any(m for j,m in enumerate(b['tests'])if j!=2):why='shiftAlsoMatches'
        elif len(types)!=1:why='moreThanOneNativeType'
        if why=='assigned':
            c['assigned']+=1
            c['oneNativeFace']+=len(face)==1
            T[k][next(iter(types))]+=1
            F[k].add(a['file'])
        else:
            rejected[k][why]+=1
        R.append([a['file'][:8],a['stream'],a['code'],k,a['keyAt'],why,
                  next(iter(types)) if why=='assigned' else None,
                  sorted(face) if why=='assigned' else []])
    counts.write_text(json.dumps(dict(byFamily=C,types=T,failures=rejected,
                                      filesWithAssignments={k:len(v)for k,v in F.items()}),
                                 indent=1,sort_keys=True)+'\n')
    proof.write_bytes(lzma.compress(json.dumps(R,separators=(',',':')).encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
