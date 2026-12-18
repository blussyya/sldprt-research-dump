"""EXP-862. Count body matches and assign only checked original record intervals."""
import collections
import json
import sys
from pathlib import Path


def compare(archive,native,fields):
    assert not native['fails'] and not native['unseen']
    seen=collections.Counter()
    native_scope={(d,i,a):(n,n0,f,atoms,owned,other,prior)
                  for d,v,i,groups in native['result'] for a,n,n0,f,atoms,owned,other,prior in groups}
    for digest,v,i,groups in archive['lists']:
        for a,n,expected,owners,records in groups:
            N,N0,f,atoms,owned,other,prior=native_scope.pop((digest,i,a))
            assert (N,N0)==(n,expected) and len(records)==n
            for j,r in enumerate(records):
                assert r[0]==a+148*j
            seen['groups']+=1
            seen['rows']+=n
            seen['countedGroups']+=n==expected
            seen['countedRows']+=n*(n==expected)
            seen['ownedGroups']+=bool(owned)
            seen['ownedRows']+=n*bool(owned)
            seen['countedOwnedGroups']+=(n==expected and bool(owned))
            for s0,atom,d0,count,pb in prior:
                if count is None:
                    continue
                seen['priorStates']+=1
                seen['samePriorAtom']+=len(pb)==1
                seen['testedVariableWords']+=n
                seen['edgeIdCoincidences']+=count
            if not fields or not owned:
                continue
            assert len(atoms)==1 and f==owners[0][2]
            def emit(a,z,k):
                fields[0].append([digest[:8],i,a,z,'compactBodyReference.'+k])
            if n==expected:
                emit(a-2,a,'bodyRecordCount')
            for p,T1,T2,atom,key in records:
                assert atom==atoms[0]
                emit(p,p+11,'unknownPrefix')
                emit(p+11,p+19,'copiedBodyAtom')
                emit(p+19,p+84,'unknownContext')
                emit(p+84,p+88,'unknownVariableWord')
                emit(p+88,p+148,'unknownTail')
    assert not native_scope
    return dict(archiveCounts=archive['counts'],nativeCounts=native['counts'],comparisons=seen,
                groups=native['result'])


if __name__=='__main__':
    O,I,N,H=[json.loads(Path(k).read_bytes()) for k in sys.argv[1:]]
    fields=[[]]
    o=compare(O,N,fields)
    h=compare(I,H,None)
    assert o['comparisons']['ownedGroups']==50 and h['comparisons']['ownedGroups']==51
    print(json.dumps(dict(original=o,independent=h,fields=fields[0]),separators=(',',':')))
