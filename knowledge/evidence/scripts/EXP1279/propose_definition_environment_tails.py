"""Add checked Definition tail ranges without replacing earlier atlas labels."""
from collections import Counter, defaultdict
import gzip
import json
import lzma
from pathlib import Path
import sys


def read(p):
    if p.suffix=='.xz':
        return json.loads(lzma.decompress(p.read_bytes()))
    if p.suffix=='.gz':
        return json.loads(gzip.decompress(p.read_bytes()))
    return json.loads(p.read_bytes())


def main(checked, gap_file, former, old_atlas, out):
    targets={(h,i):(a,z) for h,c,i,k,a,z,l,r in read(gap_file)['rows']}
    before=defaultdict(list)
    for h,i,c,a,z,names in read(former)['rows']:
        before[h,i].extend((p,q) for p,q,k in names)
    known=defaultdict(list)
    for h,i,spans in read(old_atlas):
        known[h,i].extend((a,z) for a,z,k in spans if k=='environmentBodyUnknown')
    outside=[]
    refinements=[]
    sizes=Counter()
    named=Counter()
    for r in read(checked)['rows']:
        h,i,c=r['file'],r['stream'],r['code']
        key=h,i
        fields=sorted(r['fields'])
        assert all(a<z and (not j or fields[j-1][1]<=a) for j,(a,z,k) in enumerate(fields))
        if not r['last']:
            accepted=[]
            for a,z,k in fields:
                if k.endswith('Unknown'):
                    continue
                if any(x<=a and z<=y for x,y in known[key]):
                    name='definitionEarlierEnvironment.'+k
                    accepted.append([a,z,name])
                    named[name]+=z-a
            if accepted:
                refinements.append([h,i,c,r['nameEnd'],r['bound'],accepted])
            continue
        if key not in targets:
            continue
        a,z=targets[key]
        p=r['previousTransformEnd']
        if p>=z:
            continue
        accepted=[]
        for x,y,k in fields:
            u,w=max(x,a,p),min(y,z)
            if u>=w:
                continue
            assert not any(s<w and u<t for s,t in before[key])
            name='definitionEnvironmentTail.'+k
            accepted.append([u,w,name])
            sizes[name]+=w-u
        if accepted:
            outside.append([h,i,c,a,z,accepted])
    r=dict(outside=sorted(outside),refinements=sorted(refinements),
           outsideLabels=sizes,refinedLabels=named)
    out.write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n')
    total=sum(z-a for a,z in targets.values())
    inherited=sum(max(0,min(z,q)-max(a,p))
                  for (h,i),(a,z) in targets.items() for p,q in before[h,i])
    mapped=sum(sizes.values())
    print(json.dumps(dict(selectedBeforeEXP1264=total,locatedByEXP1264=inherited,newlyLocated=mapped,
                          stillOutside=total-inherited-mapped,
                          explicitUnknown=sum(v for k,v in sizes.items() if k.endswith('Unknown')),
                          earlierRefined=sum(named.values()),outsideGaps=len(outside),
                          earlierBodies=len(refinements),outsideLabels=sizes,refinedLabels=named),sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
