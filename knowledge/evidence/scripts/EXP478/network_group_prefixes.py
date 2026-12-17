"""Frame the repeated profile prefixes in one network-blend archive."""
from collections import Counter
from pathlib import Path
import json
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,195,474)]
from arrays import inputs, u16, u32
from parameters import keyword
from profile_wire_prefix import CURVE, PROFILE, SYNC, GROUP, UNIT, declared

MOVE=declared('moMoveCopyBody_c')
VERS=struct.pack('<3iI',-12345,-12345,-12345,0)
WORDS=struct.pack('<IH',2,1)


def fields(b,r,key):
    if (b[r+83:r+91]!=key or b[r+115:r+131]!=VERS or
        b[r+159:r+168]!=UNIT+bytes(1)):
        return None
    selector,sentinel,z=struct.unpack_from('<IiI',b,r+168)
    if selector not in (1,2) or sentinel!=-1 or z:
        return None
    tags=[u16(b,r+j) for j in (180,198,202)]
    if not all(0x8000<=t<65535 for t in tags):
        return None
    if (b[r+182:r+188]!=bytes(6) or u32(b,r+188)!=selector or
        u32(b,r+192)!=selector+1 or u16(b,r+196)!=1 or
        u16(b,r+200)!=selector or u16(b,r+204)!=1 or
        u32(b,r+206)!=12 or u32(b,r+210)!=1):
        return None
    return selector,tags


def main(root,maps):
    counts=Counter()
    results=[]
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        counts['files']+=1
        if c!=16000:
            continue
        ss=f['streams']
        xml=next((s for s in ss if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        idx,_=keyword(xml) if xml else ({},{})
        ids={v[0] for v in idx}
        for stream in ss:
            if stream['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=stream['data'],stream['id']
            for m in re.finditer(re.escape(SYNC+GROUP),b):
                a,p=m.span()
                counts['declarationPairs']+=1
                stop=b.find(MOVE,p)
                if stop<0 or stop-p>20000:
                    continue
                head=b[p:p+81]
                if b[p+81:p+87]!=WORDS or not b.startswith(CURVE+PROFILE,p+87):
                    continue
                r0=p+87+len(CURVE+PROFILE)-2
                ref=b[r0+83:r0+91]
                if u32(b,r0+83) not in ids:
                    continue
                seed=fields(b,r0,ref)
                if seed is None:
                    continue
                form,tags=seed
                matches=[[a,p,r0,r0+214,form,[]]]
                rep=None
                comp_head=b[r0+2:r0+8]
                for q in re.finditer(re.escape(comp_head),b[r0+214:stop]):
                    r=q.start()+r0+214-2
                    start=r-91
                    if start<matches[-1][3] or r+214>stop or b[r-8:r-2]!=WORDS:
                        continue
                    current=tuple(u16(b,k) for k in (start,r-2,r))
                    if not all(0x8000<=t<65535 for t in current):
                        continue
                    diff=[j for j,(x,y) in enumerate(zip(head,b[start+2:r-8])) if x!=y]
                    if any(x not in (17,18) for x in diff):
                        continue
                    candidate=fields(b,r,ref)
                    if candidate is None or candidate[1]!=tags:
                        continue
                    if rep is not None and rep!=current:
                        continue
                    rep=current
                    matches.append([start,start+2,r,r+214,candidate[0],diff])
                if len(matches)<2:
                    continue
                counts['archives']+=1
                counts['prefixes']+=len(matches)
                counts['repeats']+=len(matches)-1
                counts['formOne']+=sum(row[-2]==1 for row in matches)
                counts['formTwo']+=sum(row[-2]==2 for row in matches)
                counts['componentByteDifference']+=sum(bool(row[-1]) for row in matches)
                counts['prefixBytes']+=sum(z-a for a,_,_,z,_,_ in matches)
                results.append([d,c,i,a,stop,matches])
    return dict(counts=counts,ranges=sorted(results))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
