"""EXP-365. Locate the four counted CMgr conversion tables."""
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
    for d,i,c,start,p,a,ae,b,be,k,ke,x,y,z,n,four in checked(364):
        spans=[(start,p,'classDeclaration'),(p,p+4,'headerFirstWord'),(p+4,p+8,'headerSecondWord'),
               (p+8,a,'firstCount'),(ae,b,'secondCount'),(be,k,'thirdCount'),
               (ke,ke+12,'fourthHeading'),(ke+12,ke+16,'fourthCount')]
        assert a+30*n==ae and b+16*n==be and k+8*n==ke and len(four)==n
        for i0 in range(n):
            q=a+30*i0
            spans.extend([(q,q+20,'firstRowFields'),(q+20,q+24,'conversionNumber'),
                          (q+24,q+30,'firstRowTailUnknown')])
            q=b+16*i0
            spans.extend([(q,q+4,'secondRowKey'),(q+4,q+12,'secondRowZeroAndOne'),
                          (q+12,q+16,'conversionNumber')])
            q=k+8*i0
            spans.append((q,q+8,'thirdRowPairUnknown'))
        cur=ke+16
        for q,u,v,end in four:
            assert q==cur
            spans.extend([(q,q+4,'conversionNumber'),(q+4,u,'surfaceClassTag'),
                          (u,u+2,'surfaceZeroWord'),(u+2,v,'referenceClassTag')])
            if c==15000:
                spans.extend([(v,v+9,'fourthPrefixUnknown'),(v+9,v+13,'firstHeaderWordCopy')])
                for j in range(3):
                    start0=v+13+4*j
                    spans.append((start0,start0+4,'fourthEmptyCString'))
                v+=25
            spans.extend([(v,end-8,'fourthFieldsUnknown'),(end-8,end-4,'fourthSecondWord'),
                          (end-4,end,'conversionNumberCopy')])
            cur=end
        assert cur==x and z-y==32
        spans.extend([(x,x+2,'footerSelector'),(x+2,y,'footerOptionalCString'),
                      (y,y+12,'footerFirstWords'),(y+12,y+16,'footerEmptyCString'),
                      (y+16,y+28,'footerZeroWords'),(y+28,z,'footerMinusOne')])
        check=start
        for q,m,name in sorted(spans):
            assert q==check<=m<=z
            check=m
            if q<m:
                want[d[:8],i].append((q,m,'managerConversion.'+name,364,('outside',)))
        assert check==z
    return want


def main(out):
    files=read(186,'atlas')
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    deltas=[{(d,i):r for d,i,j,r in checked(n,'delta') if j is None}
              for n in (*DELTAS,345,348,351,354,356,360,363)]
    want=annotations()
    prev=json.loads((BASE/'EXP363/counts.json').read_text())['remainingBytes']
    edits=[]
    new=Counter()
    left=Counter()
    conflicts=defaultdict(Counter)
    for sha,(code,_,_,_,ss) in files.items():
        for i,(kind,n,parts) in enumerate(ss):
            key=(sha[:8],i)
            prior=ledger.pop(key)
            for d in deltas:
                prior=merge(prior,d.pop(key,[]),n)
            patch=plan(prior,want.pop(key,[]),conflicts)
            if patch:
                edits.append([*key,None,patch])
            for a,z,nm,exp,_ in patch:
                new[code]+=z-a
            for a,z,nm,*_ in merge(prior,patch,n):
                if nm=='outside':
                    left[kind]+=z-a
    assert not want and not ledger and not any(deltas)
    assert prev['extracted']==sum(new.values())+sum(left.values())
    edits.sort(key=lambda r:r[:2])
    print(json.dumps(dict(deltaSHA256=write(out,edits),newBytesBySaveCode=new,overlap=conflicts,
                          remainingExtracted=left,
                          remainingBytes=dict(extracted=sum(left.values()),expanded=prev['expanded'])),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
