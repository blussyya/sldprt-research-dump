"""Preserve every earlier atlas label while adding the bounded ModelStamps words."""
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(src/'EXP1692'))
sys.path.insert(1,str(src/'EXP1641'))
from coverage import read, merge, checked, ATLAS_DELTAS, labelled_unknown
assert ATLAS_DELTAS[-1]==1692
files=read(186,'atlas')
words={q['h']:q for q in json.load(sys.stdin)['rows'] if q['g']=='original'}
idx={}
for h,l in files.items():
    ms=[(i,n)for i,(kind,n,_)in enumerate(l[4])if kind=='ModelStamps']
    assert len(ms)==(h in words)
    if ms:
        i,n=ms[0];assert n==12 and words[h]['c']==l[0]
        idx[h[:8],i]=words.pop(h)
assert not words and len(idx)==210
prior={(h,i):q for h,i,q in read(186,'ledger') if (h,i)in idx}
for e in ATLAS_DELTAS:
    for d,i,j,q in checked(e,'delta'):
        if j is None and (d,i) in prior:
            prior[d,i]=merge(prior[d,i],q,12)
out=[]; labels=Counter()
for k,r in sorted(idx.items()):
    assert prior[k]==[[0,12,'outside']] or tuple(prior[k][0][:3])==(0,12,'outside') and len(prior[k])==1
    assert r['active']['match'] and not r['active']['shifted']
    pair=any(p[0]==-1 for p in r['headers'])
    lk=['firstHeaderCopyLE32' if pair else 'firstWordUnknown',
         'matchingActiveConfigurationStampLE32',
         'thirdHeaderCopyLE32' if pair else 'thirdWordUnknown']
    rows=[]
    for i,s in enumerate(lk):
        name='modelStamps.'+s; labels[name]+=4
        rows.append([i*4,(i+1)*4,name,1702,'outside'])
    merge(prior[k],rows,12)
    out.append([*k,None,rows])
d=json.dumps(out,separators=(',',':')).encode()
counts=json.loads((src/'EXP1692/counts.json').read_text())
added=sum(labels.values())
unknown=sum(n for s,n in labels.items() if labelled_unknown(s))
assert (added,unknown)==(2520,72)
counts['remainingBytes']['extracted']-=added
counts['extractedExplicitUnknown']+=unknown
for k in ('newExpandedBytesByFamily',):counts.pop(k,None)
counts.update(deltaSHA256=sha256(d).hexdigest(),newExtractedBytes=added,newExpandedBytes=0,
              newExtractedBytesByFamily={'ModelStamps':added},remainingModelStamps=0,
              newBytesByLabel=dict(labels),extractedExplicitUnknownChange=unknown)
if len(sys.argv)>2:
    p=Path(sys.argv[2]);(p/'delta.json.xz').write_bytes(lzma.compress(d))
    (p/'counts.json').write_text(json.dumps(counts,sort_keys=True,indent=2)+'\n')
else:
    assert d==lzma.decompress((here/'delta.json.xz').read_bytes())
    assert counts==json.loads((here/'counts.json').read_text())
