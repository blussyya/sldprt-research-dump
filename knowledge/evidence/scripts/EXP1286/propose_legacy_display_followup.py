"""Keep only the new or specifically corrected display intervals."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys


def data(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes())


def subtract(a,z,prior):
    for x,y in prior:
        if y<=a or x>=z:
            continue
        if a<x:
            yield a,x
        a=max(a,y)
    if a<z:
        yield a,z


def main(proof,selection,covered,out):
    S=defaultdict(list)
    for h,c,i,j,k,a,z,left,right,n in data(selection):
        S[h,i,j].append((a,z))
    before={(h,i,j):[(a,z)for a,z,k in intervals]for h,i,j,intervals in data(covered)['rows']}
    report=[]
    counts=Counter()
    refinements=Counter()
    for h,i,j,c,k,copies,foot,other in data(proof)['rows']:
        key=h,i,j
        raw=[]
        corrections=[]
        for a,z in foot:
            raw.extend(((z-8,z-4,'shortFooterContextWordUnknown'),(z-4,z,'shortFooterZeroWordUnknown')))
        for a,z,(p,r,t,u,v,w,x) in other:
            corrections.extend((
                (p,r,'shortVisualPropertiesClass','legacyDisplayFooter.selectorUnknown'),
                (r,t,'appearanceRGB','legacyDisplayFooter.referenceWordUnknown')))
            raw.extend(((t,u,'appearancePrefixWordsUnknown'),(u,v,'appearanceFirstCString'),
                        (v,w,'appearanceSecondCString'),(w,x,'appearanceScalarWordsUnknown')))
        for a,z,f,s,p,role in copies:
            raw.append((a,z,role+'Unknown'))
        all_ranges=set()
        for x,y,label in raw:
            for a,z in S[key]:
                p,q=max(a,x),min(z,y)
                if p<q:
                    for u,v in subtract(p,q,before.get(key,())):
                        # Two copies can prove the same interval at the root appearance.
                        name='appearanceScalarTailCopyUnknown' if label=='visualDeclarationCopyUnknown' and c==3400 else label
                        all_ranges.add((u,v,'expandedDisplayFollowup.'+name,'outside'))
        clean=list(sorted(all_ranges | {(a,z,'expandedDisplayFollowup.'+k,old)for a,z,k,old in corrections}))
        assert all(a[1]<=z[0]for a,z in zip(clean,clean[1:]))
        for a,z,label,old in clean:
            (counts if old=='outside' else refinements)[label]+=z-a
        if clean:
            report.append((h,i,j,clean))
    out.write_text(json.dumps(dict(byLabel=counts,refined=refinements,rows=report),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(dict(byLabel=counts,refined=refinements),sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
