"""EXP-641. Compare scope words to verified source and enclosing feature headers."""
import hashlib
import json
import lzma
import struct
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,203,630)]
from feature_nodes import candidates, features_tag, inputs, xml
from feature_body_lists import ERR


def ranges(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def main(root,maps,scoped,dest,*heads):
    tails=defaultdict(list)
    headers=defaultdict(list)
    for d,i,spans in ranges(scoped):
        tails[d[:8],i].append(spans)
    for path in heads:
        for d,i,spans in ranges(path):
            headers[d[:8],i].append(spans)
    counts=Counter()
    by=defaultdict(Counter)
    extras=Counter()
    rows=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        ss={s['type']:s for s in f['streams']}
        key=ss.get('KeyWords') or ss.get('KeyWords__ZLB')
        if key is None:
            continue
        names={(int(x.get('id')),x.get('Name')) for x in xml(key) if x.get('id') and x.get('Name')}
        for s in f['streams']:
            i,b=s['id'],s['data']
            if not (current:=tails.pop((d,i),None)):
                continue
            try:
                nodes=[(a,k) for a,_,k,n in candidates(b,features_tag(b)) if (k,n) in names]
            except ERR:
                continue
            starts=[a for a,_ in nodes]
            own=defaultdict(list)
            for spans in headers[d,i]:
                a,z,_=next(x for x in spans if x[2]=='localListWords')
                j=bisect_right(starts,a)-1
                if j>=0:
                    values=struct.unpack_from(f'<{(z-a)//4}I',b,a)
                    own[nodes[j][1]].append((a,z,values,spans[-1][2]))
            c=by[code]
            for spans in current:
                a,z,_=next(x for x in spans if x[2]=='scopeWordsUnknown')
                at,_,_=next(x for x in spans if x[2]=='earlierSourceFeatureId')
                ident,x,y=struct.unpack_from('<3I',b,at)
                words=struct.unpack_from(f'<{(z-a)//4}I',b,a)
                j=bisect_right(starts,a)-1
                if j<1:
                    continue
                enclosing=[v for v in own[nodes[j][1]] if starts[j]<v[0]<a and
                           v[3]=='solidBodyReferenceDeclaration']
                c['scopesWithCheckedTail']+=1
                if len(enclosing)!=1:
                    c['noUniqueEnclosingHeader']+=1
                    continue
                header=enclosing[0][2]
                c['enclosingWordsDisjoint']+=not set(header)&set(words)
                c['enclosingWordsOverlap']+=bool(set(header)&set(words))
                c['nonzeroFirstTrailingWord']+=bool(x)
                c['firstTrailingWordInEnclosingHeader']+=bool(x and x in header)
                c['nonzeroSecondTrailingWord']+=bool(y)
                c['secondTrailingWordInEnclosingHeader']+=bool(y and y in header)
                before={k for _,k in nodes[:j]}
                src={v[2] for v in own[ident] if v[0]<starts[j] and ident in before}
                if len(src)!=1:
                    c['noUniqueSourceHeader']+=1
                    continue
                source,=src
                c['sourceHeaderCompared']+=1
                c['lastWordInSourceHeader']+=words[-1] in source
                if words[-1] in source:
                    rows.append([d,i,z-4,z])
                c['firstWordInSourceHeader']+=words[0] in source
                c['wordsEqualSourceHeader']+=words==source
                c['endsWithEntireSourceHeader']+=words[-len(source):]==source
                c['sourceHeaderOtherThan101']+=source!=(101,)
                c['longerScopeEndsWithSourceHeader']+=len(words)>len(source) and words[-len(source):]==source
                if words[-len(source):]!=source:
                    extras[code,source,words]+=1
    assert not tails
    for group in by.values():
        counts.update(group)
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts,byCode=by,rangeSHA256=hashlib.sha256(raw).hexdigest(),
                          suffixExceptions=[[*k,n] for k,n in sorted(extras.items())]),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
