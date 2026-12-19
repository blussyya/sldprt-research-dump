"""Test same-archive short class evidence on unresolved native suffixes."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

U=struct.Struct('<I')
H=struct.Struct('<H')


def identify(rows):
    types={r[2] for r in rows}
    owners={r[1] for r in rows}
    if len(types)==1 and len(rows)>=3 and len(owners)>=2:
        return next(iter(types)),len(rows),len(owners)
    return None


def run(root,maps,prior,probe,out):
    P=defaultdict(list)
    for h,i,a,t,w,*_ in json.loads(lzma.decompress(prior.read_bytes())):
        P[h,i].append((a,f'FACE_ID_2001:{t}:{w}'))
    test=defaultdict(list)
    for r in json.loads(probe.read_text())['rows']:
        test[r['file'],r['stream']].append(r)
    T=Counter()
    seen=set()
    proof=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        for s in f['streams']:
            i,b=s['id'],s['data']
            q=test.pop((h,i),())
            p=P.get((h[:8],i),())
            if not p:
                T['withoutStreamTraining']+=len(q)
                continue
            E=defaultdict(list)
            for a,t in p:
                x,o=H.unpack_from(b,a-16)[0],U.unpack_from(b,a-8)[0]
                if 32768<=x<65535:
                    E[x].append((a,o,t))
            for x,e in E.items():
                for j,(a,owner,typ) in enumerate(e):
                    answer=identify(e[:j]+e[j+1:])
                    if answer:
                        T['priorLeaveOneOut']+=1
                        T['priorLeaveOneOutExact']+=answer[0]==typ
            for r in q:
                a=r['at']
                x=H.unpack_from(b,a-16)[0]
                early=[q for q in E.get(x,()) if q[0]!=a]
                T['targetRows']+=1
                T['alreadyTrainedAtStart']+=any(a==j for j,_ in p)
                choice=identify(early)
                if choice is None:
                    continue
                y,n,owners=choice
                T['hasUniqueTrainedClass']+=1
                types=r['shiftTypes']
                exact=y in types[2]
                T['classHasExactNativeType']+=exact
                other=any(y in v for j,v in enumerate(types)if j!=2)
                T['classMatchesShiftedType']+=bool(other)
                alternative=r['shifted'][2] and len(types[2])>1
                T['resolvesMultipleUnshiftedTypes']+=exact and bool(alternative)
                T['hasOtherShiftedType']+=exact and any(r['shifted'][j] for j in (0,1,3,4))
                if not exact or other:
                    continue
                T['accepted']+=1
                width=int(y.split(':')[-1])
                T['acceptedBytes']+=4*width
                positives=[q[3] for q in r['exact'] if ':'.join(map(str,q[:3]))==y]
                proof.append(dict(file=h,stream=i,code=c,at=a,end=a+4*width,gapEnd=r['end'],
                                  trainedShortTag=x,classKind=y,trainingRows=n,trainingOwners=owners,
                                  otherNativeTypes=len(types[2])-1,shiftedOtherTypes=any(r['shifted'][j]for j in (0,1,3,4)),
                                  nativeElements=len(set(positives))))
    assert not test
    out.write_text(json.dumps(dict(totals=T,rows=sorted(proof,key=lambda q:(q['file'],q['stream'],q['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(T)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
