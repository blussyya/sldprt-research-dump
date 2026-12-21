"""Bind the later offset proposals to the actual prior residual, not its counts."""
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

root, prior, head, forms, output=map(Path,sys.argv[1:])
load=lambda p:json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes())
def checked(n,name):
    d=root/f'EXP{n}'
    p=d/name
    raw=p.read_bytes()
    expected={name:digest for digest,name in [line.split(maxsplit=1) for line in (d/'SHA256SUMS').read_text().splitlines()]}[name]
    assert sha256(raw).hexdigest()==expected
    return json.loads(lzma.decompress(raw) if p.suffix=='.xz' else raw)
def external(n,p):
    raw=p.read_bytes()
    assert sha256(raw).hexdigest()==(root/f'EXP{n}'/'delta.sha256').read_text().strip()
    return json.loads(raw)
r=load(root/'EXP1670/proof.json.xz')
base={(r['h'],r['stream'],r['frame']):r for r in r['frames']}
short={(h[:8],i,j):(h,i,j) for h,i,j in base}
assert len(short)==len(base)==289
patch=defaultdict(list)
proposal=Counter()
def add(n,h,i,j,spans,digest=None):
    k=(h,i,j) if len(h)==64 else short[h,i,j]
    assert k in base and (digest is None or digest==base[k]['expandedDigest'])
    for a,b,name,e,state in spans:
        assert 0<=a<b<=base[k]['bytes'] and e==n and state=='plain'
        patch[k].append((a,b,name,n))
        proposal[n]+=b-a
def plain(n,rows):
    seen=set()
    for h,i,j,*r in rows:
        assert (h,i,j) not in seen
        seen.add((h,i,j))
        assert len(r) in (1,2)
        add(n,h,i,j,r[-1],r[0] if len(r)==2 else None)
plain(1780,external(1780,head))
plain(1782,external(1782,forms))
for n,name in ((1781,'delta.json'),(1785,'recovered.delta.json'),(1787,'delta.json'),
              (1803,'delta.json.xz'),(1804,'delta.json.xz'),(1805,'delta.json.xz'),
              (1806,'delta.json.xz'),(1808,'delta.json.xz'),(1809,'proposal.json'),
              (1819,'delta.json.xz'),(1820,'delta.json'),(1821,'delta.json'),(1823,'delta.json'),(1832,'delta.json.xz')):
    plain(n,checked(n,name))
for r in checked(1800,'original.json.xz'):
    h,i,j,d=(r[k] for k in ('h','stream','frame','expandedDigest'))
    assert len(r['rows'])==1
    row=r['rows'][0]
    assert row['code'] in (1,3)
    a=row['offset']
    add(1800,h,i,j,[(a,a+1,'localBody.literalBodyType',1800,'plain')],d)
for r in checked(1807,'proof.json')['original']['rows']:
    h,i,j,d=(r[k] for k in ('h','stream','frame','expandedDigest'))
    spans=[]
    for _,a,b,c,e,_ in r['limits']:
        assert a+1==b and c in 'HLBT' and e==(70 if c=='T' else 63)
        spans.extend(((a,a+1,'localLimit.literalTypeCharacter',1807,'plain'),
                      (b,b+1,'localLimit.literalTermUseCharacter',1807,'plain')))
    add(1807,h,i,j,spans,d)
for h,i,j,d,_,_,(a,c),_ in checked(1811,'final-proof.json.xz')['rows']:
    assert c in ('+','-')
    add(1811,h,i,j,[(a,a+1,'localPlane.literalSenseCharacter',1811,'plain')],d)

assert proposal=={1780:24716,1781:3656,1782:10116,1785:4037,1787:1684,
                  1800:289,1803:12420,1804:4046,1805:6600,1806:192,1807:1376,
                  1808:6744,1809:1686,1811:6850,1819:10794,1820:20,1821:10576,1823:872,1832:8074}
old=load(root/'EXP1779/residual-proof.json')
prior_total=Counter()
remaining=Counter()
used=Counter()
covered=Counter()
before_frames=set()
applied_frames=[]
assert not output.exists()
prior_digest=sha256(prior.read_bytes()).hexdigest()
assert prior.with_name(prior.name+'.sha256').read_text().strip()==prior_digest
pending=output.with_name(output.name+'.tmp')
with pending.open('x') as f:
    for line in prior.open():
        h,i,j,rows=json.loads(line)
        k=h,i,j
        assert k not in before_frames and k in base
        before_frames.add(k)
        assert rows==sorted(rows) and all(z<=b[0] for (_,z,*_),b in zip(rows,rows[1:]))
        S=sorted(patch[k])
        assert all(z<=b[0] for (_,z,*_),b in zip(S,S[1:])),k
        starts=[a for a,*_ in rows]
        selected=defaultdict(list)
        for a,b,name,n in S:
            idx=bisect_right(starts,a)-1
            row=rows[idx] if idx>=0 else None
            if row and row[0]<=a<b<=row[1]:
                selected[idx].append((a,b,name,n))
                used[n]+=b-a
                continue
            left=bool(row and a<row[1])
            right=idx+1<len(rows) and rows[idx+1][0]<b
            if left or right:raise RuntimeError(f'partial previous-map overlap: {k} {a} {b} {name}')
            covered[n]+=b-a
        retained=[]
        for n,(a,b,slot,kind) in enumerate(rows):
            key=slot+'|'+kind;prior_total[key]+=b-a
            cursor=a
            for x,y,*_ in selected[n]:
                if x>cursor:retained.append([cursor,x,slot,kind])
                cursor=y
            if cursor<b:retained.append([cursor,b,slot,kind])
        for a,b,slot,kind in retained:remaining[slot+'|'+kind]+=b-a
        retained_total=sum(b-a for a,b,*_ in retained)
        applied_frames.append([*k,retained_total])
        f.write(json.dumps([*k,retained],separators=(',',':'))+'\n')

assert before_frames==base.keys() and dict(prior_total)==old['remainingByDeclaredField']
assert proposal==used+covered and sum(remaining.values())==old['remaining']-sum(used.values())
pending.rename(output)
print(json.dumps(dict(before=old['remaining'],addedByExperiment=used,
    alreadyNamedByExperiment=covered,remaining=sum(remaining.values()),remainingByDeclaredField=remaining,
    frameCount=len(applied_frames),priorSHA256=prior_digest,
    residualSHA256=sha256(output.read_bytes()).hexdigest()),sort_keys=True,separators=(',',':')))
