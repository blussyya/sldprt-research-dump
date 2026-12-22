import json,lzma
from pathlib import Path
import sys

S,F=map(Path,sys.argv[1:3])
open_report=lzma.open if F.suffix=='.xz' else open
with open_report(F,'rt') as stream:
    rows=json.load(stream)['rows']
seen={tuple(r[:5]):r[5:] for r in rows}
outside=json.loads((S/'EXP2343/proof.json').read_bytes())['rows']
inside=json.loads((S/'EXP2278/plane-final.json').read_bytes())['rows']
touched=set()
for r in outside:
    h,slot,frame,c,i,first,last,exact,term,flipped,other,shift,adjacent=r
    assert first!=last and term and not flipped and len(exact)==1
    j,L=exact[0]
    assert j==int(last)
    q=seen[h,slot,frame,c,j];n=q[1]
    assert i==(n-1 if j else 0) and q[3:5]==[L,'L'] and q[9]
    touched.add((h,slot,frame,c,j))
for r in inside:
    if not r[-1]:continue
    h,slot,frame,c,i=r[:5]
    j=int(i>0)
    q=seen[h,slot,frame,c,j];n=q[1]
    assert i==(n-1 if j else 0) and r[-1]==[q[3]] and q[4]=='L' and q[9]
    assert (h,slot,frame,c,j) not in touched
    touched.add((h,slot,frame,c,j))
assert len(touched)==136
print(json.dumps(dict(rejoined=len(touched),scope='optional rational plane charts'),sort_keys=True,separators=(',',':')))
