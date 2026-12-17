from collections import Counter,defaultdict
import json
import itertools
import math
from pathlib import Path
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,192,203)]
from arrays import arrays,inputs
from virtual import recover
from feature_nodes import candidates,features_tag,xml

def get(path):
    return json.load(open(path))
J=get(sys.argv[3])
groups={x[1]:x for x in J['edgeEnds'] if x[0]=='contourGroupProbe'}
edges=defaultdict(list)
for x in J['edgeEnds']:
    if x[0]=='contourEdgeProbe':
        edges[x[1]].append(x)
geometry=defaultdict(list)
for r in get(sys.argv[4])['rows']:
    geometry[r[0][:8],r[1]].append(r)

boxes={x[1]:x for x in J['edgeEnds'] if x[0]=='contourAfterBox'}
def closed(entries, remap):
    if len(entries)!=3 or len(set(entries))!=3:
        return False
    V=[remap.get(v,[]) for v in entries]
    if any(len(ent)!=1 for ent in V):
        return False
    (a,b),(c,d),(e,f)=[m[0] for m in V]
    return len({a,b,c,d,e,f})==3 and set(Counter([a,b,c,d,e,f]).values())=={2}

C=Counter();allrows=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    if d not in groups:
        continue
    G=groups[d]
    index=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
    roles={(int(n.get('id')),n.get('Name')):n.tag for n in xml(index) if n.get('id') and n.get('Name')}
    for s in f['streams']:
        i,b=s['id'],s['data']
        if (d,i) not in geometry or s['type']!='Config-N-ResolvedFeatures':
            continue
        scopes={r[4] for r in geometry[d,i]}
        A=list(arrays(b,c))
        extra,_=recover(b,c,A)
        A.extend(x[0] for x in extra)
        a,z,pts,lines,arcs,_=next(r for r in A if r[0] in scopes)
        assert not arcs
        symbols=[(p,k,roles[k,n]) for p,q,k,n in candidates(b,features_tag(b)) if (k,n) in roles]
        ids,pnums=defaultdict(list),defaultdict(list)
        for x in lines+arcs:
            p,n=struct.unpack_from('<2I',b,x[1])
            ends=struct.unpack_from('<2H',b,x[3])
            pnums[p].append(ends)
            ids[n].append(ends)
        names=set()
        first=[]
        signatures=[]
        for x in edges[d]:
            terms=x[6]
            owners={(v[3],v[4]) for v in terms}
            names.update(owners)
            trims=terms[1:]
            p=[v[5] for v in trims]
            C['eachNameARCOrLINEP']+=sum(len(pnums[v])==1 for v in p)
            C['namesCloseByP']+=closed(p,pnums)
            C['namesCloseBySecondID']+=closed(p,ids)
            C['namesCloseByShiftP']+=closed([n+1 for n in p],pnums)
            signatures.append(tuple(sorted((q[2],q[5]) for q in trims)))
            first.append(p[0])
        C['scope']+=1
        C['sameSignature']+=len(set(signatures))==1
        C['firstNamedTrimOrderCloses']+=closed(first,pnums)
        C['firstNamedTrimOrderClosesByID']+=closed(first,ids)
        owners={w[0] for w in names}
        actual=[(p,k,n) for p,k,n in symbols if k in owners and p<a]
        C['oneIndexedSketch']+=len(actual)==1 and actual[0][2] in ('Sketch','ProfileFeature')
        box=boxes[d]
        origin, N, M = geometry[d,i][0][-1][0][2:5]
        coords=[struct.unpack_from('<2d',b,q[3]+2) for q in pts]
        def world(p):
            x,y=coords[p]
            return tuple(origin[j]+M[3*j]*x+M[3*j+1]*y for j in range(3))
        matches=[]
        ctl,tried,counted=0,0,0
        for indices in itertools.combinations(sorted(pnums),3):
            if not closed(indices,pnums):
                continue
            counted+=1
            endpoints=set(k for key in indices for edge in pnums[key] for k in edge)
            xyz=[world(p) for p in endpoints]
            lo=[min(v[k] for v in xyz) for k in range(3)]
            hi=[max(v[k] for v in xyz) for k in range(3)]
            center=[(l+h)/2 for l,h in zip(lo,hi)]
            diagonal=math.dist(lo,hi)
            if abs(diagonal-box[8])<=1e-9 and math.dist(center,box[7])<=1e-9:
                matches.append([indices,sorted(endpoints)])
            ctl+=abs(diagonal-box[8])<=1e-9 and math.dist([center[0]+1e-6,*center[1:]],box[7])<=1e-9
        C['closedTriples']+=counted
        C['uniqueBoxMatch']+=len(matches)==1
        C['nonuniqueBoxes']+=len(matches)>1
        C['matchedBox']+=bool(matches)
        C['sameTrimPSet']+=any(set(q[0])==set(first) for q in matches)
        C['shiftedBoxMatch']+=ctl
        allrows.append([d,i,c,a,z,G[3],G[5],actual,first,[list(w) for w in signatures],box[5],matches])
print(json.dumps(dict(counts=C,rows=sorted(allrows)),indent=2,sort_keys=True))
