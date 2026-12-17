"""EXP-348. Add literal angular and reference dimension checks to the atlas."""
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,339)]
from extend import checked,merge,plan,read,write
from version_coverage import DELTAS


def main(out):
    files=read(186,'atlas')
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    deltas=[{(d,i):r for d,i,j,r in checked(n,'delta') if j is None} for n in (*DELTAS,345)]
    want=defaultdict(list)

    def add(sha,i,exp,prefix,spans):
        for a,z,k in spans:
            assert a<=z
            if a<z:
                want[sha[:8],i].append((a,z,prefix+k,exp,('outside',)))
    for sha,i,c,a,b,h,p,x,q,param,name,val,suffix in checked(346):
        spans=[(a,b,'displayDeclaration'),(b,b+151,'settingsPrefixUnknown'),
               (b+151,h,'settingsViewsAndTailUnknown'),(h,p,'handleClassTag'),
               (p,x,'handlePrefixUnknown'),(x,q,'angleDeclaration'),
               (q,q+4,'oneWord'),(q+4,param,'parameterDeclaration'),
               (param,param+2,'nameClassTag'),(param+2,name,'nameCString'),
               (name,val,'nameTail'),(val,val+8,'f64Radians')]
        if suffix:
            tx,v=suffix
            spans.extend((a,z,'displayCString') for a,z in zip(tx,tx[1:]))
            spans.append((v,v+8,'matchingF64'))
        add(sha,i,346,'angularDisplay.',spans)
    for sha,i,c,a,p,q,n,mode,small in checked(347):
        spans=[(a,p,'handleDeclaration'),(p,q,'handleFieldsUnknown'),
               (q,n,'innerDeclaration'),(n,n+4,'selector')]
        if small:
            kind,t,name,val=small
            if kind=='twoWords':
                spans.append((n+4,val,'twoWordsUnknown'))
            else:
                spans.extend([(n+4,t,'paramClassTag'),(t,t+2,'nameClassTag'),
                              (t+2,name,'nameCString'),(name,val,'nameTail'),
                              (val,val+8,'f64Value')])
        add(sha,i,347,'referenceDimension.',spans)
    previous=json.loads((BASE/'EXP345/counts.json').read_text())['remainingBytes']
    edits=[]
    new=Counter()
    left=Counter()
    overlap=defaultdict(Counter)
    for sha,(_,_,_,_,ss) in files.items():
        for i,(kind,n,parts) in enumerate(ss):
            key=(sha[:8],i)
            prior=ledger.pop(key)
            for d in deltas:
                prior=merge(prior,d.pop(key,[]),n)
            request=want.pop(key,[])
            patch=plan(prior,request,overlap)
            if patch:
                edits.append([*key,None,patch])
            for a,z,name,exp,_ in patch:
                new[exp]+=z-a
            for a,z,label,*_ in merge(prior,patch,n):
                if label=='outside':
                    left[kind]+=z-a
    assert not ledger and not want and not any(deltas)
    assert previous['extracted']==sum(new.values())+sum(left.values())
    edits.sort(key=lambda r:r[:2])
    print(json.dumps(dict(deltaSHA256=write(out,edits),newBytes=new,overlap=overlap,
                          remainingExtracted=left,
                          remainingBytes=dict(extracted=sum(left.values()),expanded=previous['expanded'])),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
