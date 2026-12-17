"""EXP-354. Locate old sketch fields without marking opaque objects decoded."""
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,339)]
from extend import checked,merge,plan,read,write
from version_coverage import DELTAS


def annotations():
    flags={(d,i,a):[p for p,_ in ff] for d,i,c,a,ff in checked(353)}
    out=defaultdict(list)
    for d,i,c,a,z,pts,ll,ar in checked(352):
        spans=[(a,a+4,'pointCount')]
        cursor=a+4
        for start,p,end,handles in pts:
            assert cursor==start
            spans.extend([(start,start+10,'pointStartUnknown'),(start+10,start+15,'marker'),
                          (start+15,p,'pointPrefixAndObjectUnknown'),(p,p+2,'pointForm'),
                          (p+2,p+18,'pointXY'),(p+18,p+20,'pointWordUnknown'),
                          (p+20,p+22,'pointUseCount')])
            k=p+22
            for x,y,tag,typ,idx in handles:
                q=y-(2 if c==1950 else 6)
                spans.extend([(k,x,'emptyOrUnknownHandleWord'),(x,q,'handleTag'),
                              (q,q+2,'handleSlot'),(q+2,y,'handleTailUnknown')])
                k=y
            spans.extend([(k,end-42,'pointHandleWordsUnknown'),
                          (end-42,end-40,'pointCentreUseCount'),
                          (end-40,end-36,'pointMinusTwo'),
                          (end-36,end,'pointTailUnknown')])
            cursor=end
        spans.append((cursor,cursor+4,'lineCount'))
        cursor+=4
        ff=iter(flags.pop((d,i,a)))
        for kind,group in [('line',ll),('arc',ar)]:
            if kind=='arc':
                spans.extend([(cursor,cursor+8,'arcCountLeadingZeroWords'),
                              (cursor+8,cursor+12,'arcCount')])
                cursor+=12
            for start,p,end,l,r,m in group:
                assert start==cursor
                flag=next(ff)
                spans.extend([(start,start+10,'segmentStartUnknown'),(start+10,start+15,'marker'),
                              (start+15,flag,'segmentPrefixAndObjectUnknown'),
                              (flag,flag+1,'segmentUseFlag'),(flag+1,p,'segmentFieldsUnknown'),
                              (p,p+4,'endpointSlots'),(p+4,p+8,'segmentWordsUnknown'),
                              (p+8,p+16,'minusOneF64')])
                if kind=='arc':
                    assert end==p+38
                    spans.extend([(p+16,p+20,'arcWordUnknown'),(p+20,p+22,'centreSlot'),
                                  (p+22,end,'arcFourMinusTwoWords')])
                else:
                    assert end==p+16
                cursor=end
        assert cursor==z and next(ff,None) is None
        for p,q,kind in spans:
            assert a<=p<=q<=z
            if p<q:
                out[d[:8],i].append((p,q,'olderSketch.'+kind,352,('outside',)))
    assert not flags
    return out


def main(out):
    files=read(186,'atlas')
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    deltas=[{(d,i):r for d,i,j,r in checked(n,'delta') if j is None} for n in (*DELTAS,345,348,351)]
    want=annotations()
    previous=json.loads((BASE/'EXP351/counts.json').read_text())['remainingBytes']
    edits=[]
    new=Counter()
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
            for a,z,label,*_ in patch:
                new[code]+=z-a
            for a,z,label,*_ in merge(prior,patch,n):
                if label=='outside':
                    left[kind]+=z-a
    assert not ledger and not want and not any(deltas)
    assert previous['extracted']==sum(new.values())+sum(left.values())
    edits.sort(key=lambda r:r[:2])
    print(json.dumps(dict(deltaSHA256=write(out,edits),newBytesBySaveCode=new,overlap=overlap,
                          remainingExtracted=left,
                          remainingBytes=dict(extracted=sum(left.values()),expanded=previous['expanded'])),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
