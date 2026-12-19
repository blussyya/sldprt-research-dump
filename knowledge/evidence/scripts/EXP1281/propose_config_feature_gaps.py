"""Clip checked light and plane bodies to still-outside configuration feature gaps."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys


def read(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes())


def main(lights,planes,location,out):
    wanted=defaultdict(list)
    src=defaultdict(list)
    for h,c,i,k,a,z,l,r,*_ in read(location)['rows']:
        if k=='Config-N' and (l,r)==('feature.tail','feature.name'):
            wanted[h,i].append((c,a,z))
    for doc in read(lights)['rows']:
        k=doc['file'],doc['stream']
        for j,r in enumerate(doc['rows']):
            role = ('ambientLightDeclaration' if j==0 else 'directionalLightDeclaration' if j==1
                    else 'directionalLightClassCopy')
            src[k].append([r['at'],r['nodeAt'],role])
            src[k].extend(r['fields'])
    for doc in read(planes)['rows']:
        src[doc['file'],doc['stream']].extend(doc['fields'])
    counts=Counter()
    sizes=Counter()
    result=[]
    left=[]
    for (h,i),gaps in sorted(wanted.items()):
        F=sorted(src[h,i])
        assert all(a<z and (not j or F[j-1][1]<=a) for j,(a,z,k) in enumerate(F))
        for c,a,z in gaps:
            clipped=[]
            for p,q,k in F:
                u,v=max(p,a),min(q,z)
                if u<v:
                    clipped.append([u,v,'configFeatureGap.'+k])
                    sizes[k]+=v-u
            counts['startGapCount']+=1
            counts['startOutside']+=z-a
            if clipped:
                measure=sum(v-u for u,v,k in clipped)
                counts['gapsWithNewRanges']+=1
                counts['gapsClosed']+=measure==z-a
                result.append([h,i,c,a,z,clipped])
                if measure!=z-a:
                    left.append([h,i,c,a,z,z-a-measure])
            else:
                left.append([h,i,c,a,z,z-a])
    counts['newlyLocated']=sum(sizes.values())
    counts['explicitUnknown']=sum(n for k,n in sizes.items() if k.endswith('Unknown'))
    counts['stillOutside']=counts['startOutside']-counts['newlyLocated']
    assert counts['stillOutside']==sum(x[-1] for x in left)
    out.write_text(json.dumps(dict(counts=counts,labels=sizes,rows=result,left=left),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(dict(counts=counts,labels=sizes),sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
