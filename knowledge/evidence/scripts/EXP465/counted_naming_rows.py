"""Read counted repeated naming rows and compare their tuples across archives."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,195)]
from arrays import inputs
from parameters import keyword

ROW=struct.Struct('<4HIII')
TUPLE=struct.Struct('<III')
HEAD=re.compile(rb'(?=.[\x80-\xfe]...[\x80-\xfe])',re.DOTALL)


def groups(b):
    stop=0
    for m in HEAD.finditer(b):
        a=m.start()
        if a<max(2,stop) or a+80>len(b):
            continue
        count=struct.unpack_from('<H',b,a-2)[0]
        end=a+20*count
        if count<4 or end>len(b):
            continue
        head=b[a:a+16]
        if b[a+20:a+36]!=head or b[end-20:end-4]!=head or b[end:end+16]==head:
            continue
        if any(b[p:p+16]!=head for p in range(a+40,end-20,20)):
            continue
        rr=[ROW.unpack_from(b,p) for p in range(a,end,20)]
        if len({r[-1] for r in rr})!=count:
            continue
        stop=end
        yield a-2,end,rr


def copies(b,pre):
    if b is None:
        return None
    raw=struct.pack('<II',*pre)
    ret=[]
    shifted=set()
    for m in re.finditer(re.escape(raw),b):
        q=m.start()
        if q+12<=len(b):
            ret.append(struct.unpack_from('<I',b,q+8)[0])
        if q+14<=len(b):
            shifted.add(struct.unpack_from('<I',b,q+10)[0])
    return ret,shifted


def main(root,maps):
    counts=Counter()
    rows=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        ss=f['streams']
        xml=next((s for s in ss if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        key,_=keyword(xml) if xml else ({},{})
        ids={k[0] for k in key}
        view=next((s['data'] for s in ss if s['type']=='VisualStates'),None)
        cfg={s['name'].casefold():s['data'] for s in ss if s['type']=='Config-N'}
        counts['files']+=1
        for st in ss:
            if st['type']!='Config-N-ResolvedFeatures':
                continue
            b=st['data']
            counts['streams']+=1
            config=cfg.get(st['name'].casefold().removesuffix('-resolvedfeatures'))
            caches=[{},{}]
            for a,z,rr in groups(b):
                n=len(rr)
                prefix=rr[0][4:6]
                target={r[-1] for r in rr}
                result=[]
                matches=[]
                for k,data in enumerate((config,view)):
                    if prefix not in caches[k]:
                        caches[k][prefix]=copies(data,prefix)
                    found=caches[k][prefix]
                    if found is None:
                        result.append(None)
                        matches.append(None)
                        continue
                    ordered,shifted=found
                    cand=[x for x in ordered if x in target]
                    hist=Counter(cand)
                    matches.append((cand,hist))
                    result.append([len(hist),len(cand),len(target&shifted)])
                both=all(m is not None for m in matches)
                same=both and matches[0][1]==matches[1][1]
                nonempty_both=both and bool(matches[0][1]) and bool(matches[1][1])
                id_hit=prefix[0] in ids
                counts['groups']+=1
                counts['rows']+=n
                counts['bytes']+=z-a
                counts['keywordIDMatched']+=id_hit
                counts['shiftedIDMatched']+=prefix[0]+1 in ids
                counts['comparedBoth']+=both
                counts['nonemptyBoth']+=nonempty_both
                counts['equalNonemptyMultiset']+=same and nonempty_both
                counts['equalNonemptyOrder']+=same and nonempty_both and matches[0][0]==matches[1][0]
                counts['hasAnyCopy']+=any(test and test[0] for test in result)
                counts['allRowsInBoth']+=nonempty_both and all(test[0]==n for test in result)
                counts['allRowsInEither']+=any(test and test[0]==n for test in result)
                rows.append([d,code,st['id'],a,z,n,id_hit,*result,same])
    return dict(counts=counts,ranges=sorted(rows))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
