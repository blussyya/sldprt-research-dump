"""EXP-351. Add reverse angular frames and parent-configuration sketch lists."""
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,339,338)]
from extend import checked,merge,plan,read,write
from merge_tail_and_chain import disjoint
from version_coverage import DELTAS


def main(out):
    files=read(186,'atlas')
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    deltas=[{(d,i):r for d,i,j,r in checked(n,'delta') if j is None} for n in (*DELTAS,345,348)]
    want=defaultdict(list)

    def add(sha,i,exp,prefix,spans):
        for a,z,k in spans:
            assert a<=z
            if a<z:
                allowed=('outside','configEmbedded.sketchArray') if exp==350 else ('outside',)
                want[sha[:8],i].append((a,z,prefix+k,exp,allowed))

    for sha,i,c,start,b,h,h_end,a,parm,p,name,v,tags,proof in checked(349):
        tx,x=proof
        spans=[(start,b,'displayTag'),(b,b+151,'settingsPrefixUnknown'),
               (b+151,h,'settingsViewsAndTailUnknown'),(h,h_end,'handleTag'),
               (h_end,a,'handleBodyUnknown'),(a,parm-4,'angleTag'),
               (parm-4,parm,'oneWord'),(parm,p,'parameterTag'),
               (p,p+2,'nameTag'),(p+2,name,'nameCString'),(name,v,'nameTail'),
               (v,v+8,'f64Radians')]
        spans.extend((a,z,'displayCString') for a,z in zip(tx,tx[1:]))
        spans.append((x,x+8,'duplicatedF64'))
        add(sha,i,349,'angularShape.',spans)

    for sha,i,c,a,z,np,nl,na,fields in checked(350):
        assert len(fields)==np+nl+na
        spans=[(a,a+4,'pointCount')]
        q=a+4
        for k,(start,ref,at,data,end) in enumerate(fields):
            if q<start:
                spans.append((q,start,'listHeaderUnknown'))
            assert q<=start<=ref<=at<=data<=end
            spans.extend([(start,ref,'prefixUnknown'),(ref,at,'objectUnknown'),
                          (at,data,'attributesUnknown')])
            if k<np:
                spans.extend([(data,data+2,'pointFieldUnknown'),
                              (data+2,data+18,'pointXY'),
                              (data+18,data+20,'pointFieldUnknown'),
                              (data+20,data+22,'pointUseCount'),
                              (data+22,end,'pointTailUnknown')])
            else:
                spans.append((data,data+4,'endpointSlots'))
                if k<np+nl:
                    spans.append((data+4,end,'lineTailUnknown'))
                else:
                    spans.extend([(data+4,end-20,'arcTailUnknown'),
                                  (end-20,end-18,'centreSlot'),
                                  (end-18,end,'arcExtraUnknown')])
            q=end
        spans.append((q,z,'listTailUnknown'))
        add(sha,i,350,'configurationSketch.',spans)

    previous=json.loads((BASE/'EXP348/counts.json').read_text())['remainingBytes']
    edits=[]
    new=Counter()
    refined=Counter()
    left=Counter()
    overlap=defaultdict(Counter)
    incoming=Counter()
    for sha,(_,_,_,_,ss) in files.items():
        for i,(kind,n,parts) in enumerate(ss):
            key=(sha[:8],i)
            prior=ledger.pop(key)
            for d in deltas:
                prior=merge(prior,d.pop(key,[]),n)
            request=want.pop(key,[])
            patch=plan(prior,disjoint(request,incoming),overlap)
            if patch:
                edits.append([*key,None,patch])
            for a,z,name,exp,old in patch:
                counter=new if old=='outside' else refined
                counter[exp]+=z-a
            for a,z,label,*_ in merge(prior,patch,n):
                if label=='outside':
                    left[kind]+=z-a
    assert not ledger and not want and not any(deltas)
    assert previous['extracted']==sum(new.values())+sum(left.values())
    edits.sort(key=lambda r:r[:2])
    print(json.dumps(dict(deltaSHA256=write(out,edits),newBytes=new,refinedBytes=refined,overlap=overlap,
                          incomingOverlap=incoming,remainingExtracted=left,
                          remainingBytes=dict(extracted=sum(left.values()),expanded=previous['expanded'])),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
