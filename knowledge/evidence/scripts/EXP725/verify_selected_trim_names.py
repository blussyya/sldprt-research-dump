from collections import Counter,defaultdict
import json,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,192)]
from arrays import arrays,inputs
from virtual import recover
def load(p):return json.load(open(p))
W={r[1]:r for r in load(sys.argv[3])['edgeEnds'] if r[0]=='profileNameList'}
SK={r[1]:r for r in load(sys.argv[3])['edgeEnds'] if r[0]=='sketchClosed'}
J=load(sys.argv[3])['edgeEnds']
boxes=defaultdict(list)
for x in J:
    if x[0]=='contourAfterBox':
        boxes[x[1]].append(x)
edgeNames=defaultdict(list)
for x in J:
    if x[0]=='contourEdgeProbe':
        edgeNames[x[1]].append(x)
C=Counter();res=[]
assert not any(r[0]=='profileNameList' for path in sys.argv[4:] for r in load(path)['edgeEnds'])
decl=lambda name:struct.pack('<3H',65535,1,len(name))+name.encode()
ICE=decl('moICE_c')
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    if d not in W:
        continue
    w=W[d]
    a=SK[d][4]+2
    for s in f['streams']:
        i,b=s['id'],s['data']
        p=w[9]
        if s['type']!='Config-N-ResolvedFeatures' or b[p:p+len(ICE)]!=ICE:
            continue
        A=list(arrays(b,c))
        extra,_=recover(b,c,A)
        A.extend(x[0] for x in extra)
        a,z,pts,L,arcs,_=next(x for x in A if x[0]==a)
        values=[struct.unpack_from('<2I',b,q[1]) for q in L+arcs]
        p0={p for p,i in values}
        n0={i for p,i in values}
        right=[r[6] for r in w[10] if r[2]=='moSegmRightTrimEdgeIdRep_c']
        left=[r[6] for r in w[10] if r[2]=='moSegmLeftTrimEdgeIdRep_c']
        C['allSavedIdsHaveRightName']+=n0<=set(right)
        C['allSavedPNumbersHaveRightName']+=p0<=set(right)
        C['knownIdsAppearingInRightNames']+=len(n0&set(right))
        C['knownPAppearingInRightNames']+=len(p0&set(right))
        C['savedArraysCount']+=len(n0)
        C['rightNames']+=len(right)
        C['leftNames']+=len(left)
        C['allLeftNumbersAlsoRight']+=set(left)<=set(right)
        C['duplicateSameClassWord']+=len(right)!=len(set(right)) or len(left)!=len(set(left))
        C['zeroRightTail']+=all(q[7]==0 for q in w[10])
        def left_names(group):
            rows=[q for q in edgeNames[d] if group[3]<=q[3]<group[5]]
            assert len(rows)==3
            keys=[[r[5] for r in q[6] if r[2]=='moSegmLeftTrimEdgeIdRep_c'] for q in rows]
            assert all(len(v)==1 for v in keys)
            return tuple(v[0] for v in keys)
        selected=[left_names(q) for q in boxes[d] if w[3]>q[3]>SK[d][5]]
        inline=[left_names(q) for q in boxes[d] if q[3]<SK[d][5]]
        C['selectedDistinctLeftKeys']+=len({v[0] for v in selected})==len(selected)
        C['selectedContourEachHasSameLeftKey']+=sum(len(set(v))==1 for v in selected)
        selectOrder=[t[0] for t in selected]
        inlineOrder=[t[0] for t in inline]
        C['leftSetEqualsSelectedContourKeys']+=set(left)==set(selectOrder)
        C['leftAsChooserOrder']+=left==selectOrder
        C['leftAsInlineOrder']+=left==inlineOrder
        C['leftAsReverseChooserOrder']+=left==selectOrder[::-1]
        C['leftAsIncrementedKeys']+=set(left)=={n+1 for n in selectOrder}
        res.append([d,i,c,a,z,p,len(values),sorted(n0),sorted(p0),right,left,selectOrder,inlineOrder])
print(json.dumps(dict(counts=C,rows=sorted(res)),indent=2,sort_keys=True))
