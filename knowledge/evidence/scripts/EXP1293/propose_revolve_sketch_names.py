"""Clip checked Rotation-bound sketch tables against the EXP-1291 atlas."""
from collections import Counter, defaultdict
import importlib.util
import json
import lzma
from pathlib import Path
import sys


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes())


def selected(index):
    out=defaultdict(list)
    for h,c,i,k,lo,hi,l0,l1,*_ in load(index)['rows']:
        if c==9000 and k=='Config-N-ResolvedFeatures' and (
                l0,l1)==('wrappedContour.boxDiagonalMetres','legacyRevolve.featureTag'):
            out[h,i].append([lo,hi])
    assert sum(len(rr) for rr in out.values())==125
    assert sum(z-a for rr in out.values() for a,z in rr)==21950
    return out


def existing_fields(base,stream_keys):
    spec=importlib.util.spec_from_file_location('exp1291_atlas',base/'EXP1291'/'coverage.py')
    atlas=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(atlas)
    ledger={(h,i):r for h,i,r in atlas.read(186,'ledger') if (h,i) in stream_keys}
    f=atlas.read(186,'atlas')
    sizes={key:f[d][4][key[1]][1] for key,d in stream_keys.items()}
    previous={}
    for n in atlas.ATLAS_DELTAS:
        for h,i,j,patch in atlas.checked(n,'delta'):
            key=h,i
            if j is not None or key not in ledger:
                continue
            ledger[key]=atlas.merge(ledger[key],patch,sizes[key])
            if n==1290:
                previous[key]=patch
    return ledger,previous


def main(base,index,proof,out):
    bounds=selected(index)
    source={}
    for r in load(proof)['rows']:
        h,i,c,_,_,a,q,b,stop,nn,contour,array,marks=r
        if c==9000 and a is not None:
            assert contour['contourPairs']==nn and stop-b==2
            source[h,i,a,b]=marks
    keys={(h[:8],i):h for h,i in bounds}
    atlas,previous=existing_fields(base,keys)
    by=Counter()
    proposals,left=[],[]
    newly_covered_intervals=0
    prior_1290=0
    for (h,i),intervals in sorted(bounds.items()):
        key=h[:8],i
        desired=[]
        remainder=[]
        for a,z in sorted(intervals):
            assert (h,i,a,z) in source
            fresh=source[h,i,a,z]
            assert all(u[1]<=v[0] for u,v in zip(fresh,fresh[1:]))
            before=sum(max(0,min(z,e)-max(a,s)) for s,e,*_ in previous.get(key,()))
            prior_1290+=before
            was=len(desired)
            for p,q,label,*_ in atlas[key]:
                if label!='outside' or p>=z or q<=a:
                    continue
                c,d=max(a,p),min(q,z)
                pos=c
                for lo,hi,k in fresh:
                    u,v=max(pos,lo),min(d,hi)
                    if u>=v:
                        continue
                    if pos<u:
                        remainder.append([pos,u])
                    tag='legacySketchNames.'+k
                    desired.append([u,v,tag])
                    by[tag]+=v-u
                    pos=v
                if pos<d:
                    remainder.append([pos,d])
            newly_covered_intervals+=len(desired)>was
        if desired:
            proposals.append([h,i,desired])
        if remainder:
            left.append([h,i,remainder])
    assert not prior_1290
    n=sum(by.values())
    unknown=sum(v for k,v in by.items() if k.endswith('Unknown'))
    remain=sum(z-a for *_,rows in left for a,z in rows)
    d=dict(added=n,unknown=unknown,remaining=remain,prior1290Overlap=prior_1290,
           changedGapCount=newly_covered_intervals,byLabel=by,proposals=proposals,left=left)
    out.write_text(json.dumps(d,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps({k:v for k,v in d.items() if k not in ('proposals','left')},sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
