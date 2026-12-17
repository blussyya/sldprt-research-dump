"""EXP-356. Add silhouette wrapper fields to the extracted stream maps."""
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,339)]
from extend import checked,merge,plan,read,write
from version_coverage import DELTAS


def annotations():
    want=defaultdict(list)
    for d,i,c,a,p,q,r,z,kind,layout,info in checked(355):
        spans=[(a,p,'wrapperDeclaration')]
        if layout=='ordinary':
            spans.extend([(p,p+2,'componentTag'),(p+2,p+4,'componentMarker'),
                          (p+4,q-1,'componentFieldsUnknown'),(q-1,q,'oneZeroByte')])
        else:
            x,names,types=info
            spans.append((p,x,'contextHeader'))
            observed=[(x,y,'externalCString') for x,y in names]
            observed.extend(tuple(x) for x in types)
            for u,v,label in sorted(observed):
                spans.extend([(x,u,'contextFieldsUnknown'),(u,v,label)])
                x=v
            spans.append((x,q,'contextFieldsUnknown'))
        spans.extend([(q,r,'referenceDeclaration'),(r,r+8,'twoFFFFWords'),
                      (r+8,r+20,'prefixFieldsUnknown'),(r+20,r+36,'twoF64Sentinels'),
                      (r+36,z,'finalZeroWord')])
        for x,y,name in spans:
            assert a<=x<=y<=z
            if x<y:
                allowed=('outside','olderSketch.segmentPrefixAndObjectUnknown','sketch.object',
                         'recovered.externalUnknown','configurationSketch.objectUnknown')
                want[d[:8],i].append((x,y,'silhouette.'+name,355,allowed))
    return want


def main(out):
    files=read(186,'atlas')
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    deltas=[{(d,i):r for d,i,j,r in checked(n,'delta') if j is None} for n in (*DELTAS,345,348,351,354)]
    want=annotations()
    previous=json.loads((BASE/'EXP354/counts.json').read_text())['remainingBytes']
    edits=[]
    new=Counter()
    refined=Counter()
    left=Counter()
    overlap=defaultdict(Counter)
    for sha,(code,_,_,_,ss) in files.items():
        for i,(kind,n,parts) in enumerate(ss):
            key=(sha[:8],i)
            prior=ledger.pop(key)
            for d in deltas:
                prior=merge(prior,d.pop(key,[]),n)
            patch=plan(prior,want.pop(key,[]),overlap)
            if patch:
                edits.append([*key,None,patch])
            for a,z,label,exp,old in patch:
                counter=new if old=='outside' else refined
                counter[code]+=z-a
            for a,z,label,*_ in merge(prior,patch,n):
                if label=='outside':
                    left[kind]+=z-a
    assert not ledger and not want and not any(deltas)
    assert previous['extracted']==sum(new.values())+sum(left.values())
    edits.sort(key=lambda r:r[:2])
    print(json.dumps(dict(deltaSHA256=write(out,edits),newBytesBySaveCode=new,
                          refinedBytesBySaveCode=refined,overlap=overlap,remainingExtracted=left,
                          remainingBytes=dict(extracted=sum(left.values()),expanded=previous['expanded'])),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
