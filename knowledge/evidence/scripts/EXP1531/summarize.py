"""Keep native side-pair, radius and archive-word comparisons separate."""
from collections import defaultdict
import json
from pathlib import Path
import struct
import sys

L,N=map(Path,sys.argv[1:])
r,=json.loads(L.read_text())['rows']
n=json.loads(N.read_text())
want=[sorted(v[-1]) for v in r['inputTrees']]
assert len(want)==len(set(map(tuple,want)))==4
by=defaultdict(list)
for k,edge,sides,curve,_,_ in n['adj']:
    by[tuple(k)].append([edge,sides,curve])
joined=[]
for state,rows in by.items():
    v=[[x[0] for x in rows if x[1]==pair and x[2]=='LINE'] for pair in want]
    if all(len(w)==1 for w in v):joined.append([state,[w[0] for w in v]])
assert all(v==[79,80,81,82] for _,v in joined)
_,p,scalar,shifts=r['radiusCandidates'][0]
assert len(r['radiusCandidates'])==1 and not any(shifts)
out=[]
for state,kind,id,index,w,shape,value in n['rows']:
    if kind=='FACE_ID_2001' and w[:4]==[72,225,1582601872,0] and shape=='CYLINDER':
        out.append([state,id,w[4],struct.pack('<d',value)==struct.pack('<d',scalar)])
states=sorted({tuple(x[0]) for x in n['rows']},key=str)
assert out and all(x[-1] for x in out)
print(json.dumps(dict(arcNameAdjacentLinePairs=joined,checkedNamedStates=states,
    d1={'offset':p,'radiusMetres':scalar,'nativeBitMatches':out},separateReferenceCopies=r['referenceCopies']),
    sort_keys=True,separators=(',',':')))
