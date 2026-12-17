"""Join temporary-axis candidates to the body states of the indexed source box."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys
G={(r[0],r[1],r[3]):r for r in json.load(open(sys.argv[1]))['rows']}
S=json.load(open(sys.argv[2]))['rows']
B=defaultdict(list); A=defaultdict(list)
boxpath=Path(sys.argv[3])
boxdata=lzma.open(boxpath,'rt') if boxpath.suffix=='.xz' else boxpath.open()
with boxdata as source:
 boxes=json.load(source)['rows']
for r in boxes:
 B[r[0],r[1],r[4],r[6]].append(r)
 A[r[0],r[1]].append(r)
C=Counter();Q=[]
for s in S:
 d,i,c,at,_,key,name,ids,*_=s
 if name is None or not ids:continue
 C['exactWithNamedSource']+=1
 g=G[d,i,at]
 off,feature,role=name
 h=B[d,i,feature,off]
 if not h:continue
 C['boxAtSameFeature']+=1
 D={(state,stage,b):A for state,stage,T in g[-3] for b in {a[1] for a in T}
                     for A in [[a for a in T if a[1]==b]]}
 C['oneFaceBefore']+=len(ids)==1
 possible=[box for box in A[d,i] if box[4]!=feature and box[6]<at and box[10]]
 if possible:
  near=min(possible,key=lambda box:(abs(box[6]-off),box[6]))
  control={('final' if k=='current' else k,stage,b) for k,stage,b,*_ in near[10]}
  other=sorted({m[0] for r in D.keys()&control for m in D[r]})
  C['neighborBoxCompared']+=1
  C['neighborBoxAlsoMatches']+=bool(other)
 else:
  near=None;other=[]
 for box in h:
  states={('final' if k=='current' else k,stage,b) for k,stage,b,*_ in box[10]}
  if states:C['boxWithExactStates']+=1
  overlap=sorted(D.keys() & states)
  if overlap:C['sameBodyState']+=1
  if any(k=='history' for k,_,_ in overlap):C['sameEarlierBodyState']+=1
  if any(k=='final' for k,_,_ in overlap):C['sameFinalBodyState']+=1
  if overlap and box[14]:C['directNamedBox']+=1
  selected=sorted({m[0] for r in overlap for m in D[r]})
  cols=[(family,stage,b,sorted({m[0] for m in D[family,stage,b]})) for family,stage,b in overlap]
  if len(selected)==1:
   C['oneFaceAfter']+=1
   if len(ids)>1:C['boxDisambiguatesFace']+=1
  if states and not overlap:C['boxAxisDiffer']+=1
  Q.append([d,i,c,at,feature,off,role,box[3],box[14],sorted(states),cols,ids,selected,None if near is None else near[4],other])
print(json.dumps(dict(counts=C,rows=sorted(Q)),indent=2))
