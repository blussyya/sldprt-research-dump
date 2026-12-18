"""Compare exact style blocks between independently identified font records."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
for exp in (183,550):
    sys.path.insert(0,str(BASE/f'EXP{exp}'))
from arrays import inputs
from dimension_style_tails import ENV, REL, fonts

T = {int(w):x for w,x in json.loads(Path(__file__).with_name('templates.json').read_text()).items()}


def inspect(root,maps):
    want = defaultdict(list)
    for w,(f,i,at,digest) in T.items():
        want[f,i].append((w,at,digest))
    refs = {}
    counts = defaultdict(Counter)
    indices = defaultdict(Counter)
    rows = []
    for f in inputs(root,maps):
        code = f['version']
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            i,b = s['id'],s['data']
            for w,a,digest in want.pop((f['sha'],i),()):
                ref = b[a:a+w]
                assert sha256(ref).hexdigest()==digest
                refs[w] = ref
            a = b.find(REL)
            z = b.find(ENV,a+len(REL)) if a>=0 else -1
            if z<0:
                continue
            seq = list(fonts(b,a+len(REL),z,68 if code>=17000 else 64))
            for j,((_,p),(q,_)) in enumerate(zip(seq,seq[1:])):
                w = q-p
                if w not in T:
                    continue
                digest = T[w][3]
                C = counts[w]
                C['candidate']+=1
                C['shiftEarly']+=sha256(b[p-2:q-2]).hexdigest()==digest
                C['shiftLate']+=sha256(b[p+2:q+2]).hexdigest()==digest
                if sha256(b[p:q]).hexdigest()==digest:
                    C['exact']+=1
                    indices[w][j]+=1
                    rows.append([f['sha'],i,code,j,p,q])
    return dict(counts=counts,fontOrdinals=indices,rows=sorted(rows)),refs


def run(original,first,held,second):
    A,R = inspect(original,first)
    B,_ = inspect(held,second)
    assert set(R)==set(T)
    a,b = R[233],R[234]
    deletions = [i for i in range(len(b)) if b[:i]+b[i+1:]==a]
    assert deletions and all(b[i]==0 for i in deletions)
    shared = all(R[w][:34]==b[:34] for w in (98,99,129,147,189,233,234))
    assert shared
    print(json.dumps(dict(original=A,held=B,removableZeroOffsets=deletions,commonPrefixBytes=34),
                     sort_keys=True,indent=1))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
