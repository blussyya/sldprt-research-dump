"""Map checked face poses and distinguish strong source-key matches."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import math
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('previous',BASE/'EXP1129'/'coverage.py')
A = module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write

sys.path[:0]=[str(BASE / name) for name in ('EXP183','EXP226')]
from arrays import inputs, u16
from face_poses import pose


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()))


def main(delta, root, maps, support, finite):
    R = load(support)
    F = {(r['stream'],r['at']):r for r in load(finite)}
    h = R[0]['file']
    wanted = defaultdict(set)
    placements = defaultdict(set)
    keyCounts = Counter()
    for r in R:
        assert r['file']==h
        if not r['p']['faces']:
            continue
        assert r['p']['control']>1e-9
        i=r['stream']
        if r['poseKind']=='repeatedFace':
            placements[i].add(r['poseAt'])
        if len(r['primary'])==1 and not r['s']['faces']:
            label='preloadedSideName.primarySketchKey'
        else:
            x=F[i,r['at']]
            peers=x['primaryBySource']
            if not (len(peers)==2 and peers[0]['faces'] and peers[0]['faces']==peers[1]['faces'] and
                    x['secondary']['min'] is not None and not x['secondary']['faces']):
                continue
            assert x['secondary']['min']>1e-9
            label='preloadedSideName.primarySketchKeyCoincidentSpan'
        keyCounts[label]+=1
        a=r['at']+16
        wanted[h[:8],i,None].add((a,a+4,label))
    assert sum(keyCounts.values())==644
    f=next(f for f in inputs(root,maps) if f['sha']==h)
    for i,targets in placements.items():
        assert len(targets)==1
        p,=targets
        b=next(s['data'] for s in f['streams'] if s['id']==i)
        assert 0x8000<=u16(b,p-2)<0xffff
        O,N,flag,M,at,V,end=pose(b,p)
        assert math.dist(N,M[2::3])<=1e-12
        assert math.dist(V,tuple(-sum(O[k]*M[k*3+j]for k in range(3))for j in range(3)))<=1e-12
        fields=[(p-2,p,'shortTagUnknown'),(p,p+24,'originMetres'),(p+24,p+48,'normal'),
                (p+48,p+49,'rotationFlag'),(at,at+24,'projectedOriginMetres'),(at+24,at+32,'observedUnitScale'),
                (at+32,end,'boundedTailUnknown')]
        if flag:
            fields.append((p+49,at,'rotationRows'))
        for a,z,label in fields:
            wanted[h[:8],i,None].add((a,z,'repeatedFacePlanePose.'+label))
    assert len(placements)==4
    older=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')if j is None and d==h[:8]}
           for n in A.ATLAS_DELTAS]
    base={(d,i):rows for d,i,rows in read(186,'ledger')if d==h[:8]}
    atlas=read(186,'atlas')[h][-1]
    counts=json.loads((BASE/'EXP1129'/'counts.json').read_text())
    added,refined,overlaps=Counter(),Counter(),defaultdict(Counter)
    output=[]
    unknown=0
    for key,requests in sorted(wanted.items()):
        d,i,_=key
        kind,size,_=atlas[i]
        assert kind=='Config-N-ResolvedFeatures'
        r=base[d,i]
        for layer in older:
            if q:=layer.get(key):
                r=merge(r,q,size)
        permit=tuple({'outside',*(l for _,_,l,*_ in r if A.labelled_unknown(l))})
        candidates=[]
        for a,z,label in requests:
            allowed=permit+('preloadedSideName.nativeIntegerWord5',)if label.startswith('preloadedSideName.')else ('outside',)
            candidates.append((a,z,label,1130,allowed))
        chosen=plan(r,candidates,overlaps)
        if chosen:
            output.append([*key,chosen])
        for a,z,l,_,old in chosen:
            (added if old=='outside' else refined)[l]+=z-a
            unknown+=(z-a)*(A.labelled_unknown(l)-A.labelled_unknown(old))
    n,ref=sum(added.values()),sum(refined.values())
    counts.update(newExtractedBytes=n,refinedExtractedBytes=ref,byLabel=added,refinedByLabel=refined,
                  byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(output),conflicts=overlaps,
                  deltaSHA256=write(delta,output),strongKeyComparisons=keyCounts)
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
