"""Measure named Definition settings copies after the checked display-root frame."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

from check_definition_environment_tails import ROOT, SHIFT, inputs, transform


def read(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes())


def main(root,maps,digest,out):
    indexed=defaultdict(list)
    for r in read(digest)['rows']:
        if r['partialDisplayCopies']:
            indexed[r['file']].append(r)
    groups=defaultdict(Counter)
    report=[]
    for f in inputs(root,maps):
        k=f['sha']
        rows=indexed.pop(k,[])
        streams={s['id']:s for s in f['streams']}
        for r in rows:
            b=streams[r['stream']]['data']
            p=r['previousTransformEnd']
            q=r['settingsEnd']
            x=r['nameEnd']+13
            frame=b[x:p]
            root_at=b.find(ROOT)
            root=transform(b,root_at+16,len(b)) if root_at in (16,20) else None
            ref=b[root_at+16:root[1]] if root else b''
            C=groups['last' if r['last'] else 'earlier']
            for i,o in r['partialDisplayCopies']:
                s=streams[i]['data']
                if b[p:p+51]!=s[o:o+51]:
                    raise ValueError('Partial copy no longer matches')
                starts_with_frame=o>=len(frame) and s[o-len(frame):o]==frame
                starts_with_root=bool(ref and o>=len(ref) and s[o-len(ref):o]==ref)
                C['candidates']+=1
                C['samePrecedingFrame']+=starts_with_frame
                C['samePrecedingRoot']+=starts_with_root
                if not starts_with_frame:
                    continue
                n=51
                while p+n<q and b[p+n:p+n+1]==s[o+n:o+n+1]:
                    n+=1
                C['exactCopyBytes'+str(n)]+=1
                shifted=[b[p:p+51]==s[o+d:o+d+51] for d in SHIFT]
                for d,yes in zip(SHIFT,shifted):
                    C[f'shift:{d:+d}']+=yes
                report.append([k,r['stream'],r['code'],p,q,i,o,n,r['last'],starts_with_root,shifted])
    if indexed:
        raise ValueError('Fixture missing')
    out.write_text(json.dumps(dict(counts=groups,rows=sorted(report)),sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(groups,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
