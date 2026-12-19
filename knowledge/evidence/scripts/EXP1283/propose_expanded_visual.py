"""Clip checked spans to the expanded VisualStates intervals still outside the atlas."""
import json
import lzma
from collections import Counter
from pathlib import Path
import sys


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes())


def clip(request,atlas):
    for a,z,old,*_ in atlas:
        if old!='outside':
            continue
        p=a
        for b,e,label in request:
            s,t=max(p,b),min(e,z)
            if p<s<t:
                yield p,s,None
            if s<t:
                p=t
                yield s,t,'expandedVisual.'+label
            if p==z:
                break
        if p<z:
            yield p,z,None


def main(proof,selection,out):
    seen={(d,i,j):(c,ss) for d,i,j,c,rows,qual,ss in load(proof)['results']}
    proposal=[]
    remaining=[]
    by=Counter()
    codes=Counter()
    for d,i,j,c,n,atlas in load(selection):
        code,rows=seen.get((d,i,j),(c,[]))
        assert code==c
        yes,no=[],[]
        for a,z,label in clip(rows,atlas):
            if label is None:
                no.append([a,z])
                codes[str(c)+'.remaining']+=z-a
            else:
                yes.append([a,z,label])
                by[label]+=z-a
                codes[str(c)+'.added']+=z-a
        if yes:
            proposal.append([d,i,j,yes])
        if no:
            remaining.append([d,i,j,no])
    known=sum(v for k,v in by.items() if not k.lower().endswith('unknown'))
    additions=sum(by.values())
    left=sum(z-a for *_,ls in remaining for a,z in ls)
    assert additions+left==8246
    result=dict(proposals=proposal,remaining=remaining,byLabel=dict(by),byCode=dict(codes),
                added=additions,unknown=additions-known,left=left)
    out.write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('proposals','remaining')},sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
