from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,203,226)]
from arrays import inputs
from face_poses import FACE,pose
from feature_nodes import xml,features_tag,candidates

J=json.load(open(sys.argv[3]))['edgeEnds']
byKind=defaultdict(dict)
boxes=defaultdict(list)
branches=defaultdict(list)
for r in J:
    if r[0] in ('placementRestored','profileChooserEnd','profileCountedChooser','profileChooserOwner'):
        byKind[r[0]][r[1]]=r
    if r[0]=='laterContour':
        branches[r[1]].append(r)
    if r[0]=='contourAfterBox':
        boxes[r[1]].append(r)
C=Counter()
out=[]
maximum=0.
C['wrongWidthAccepted']=sum(x[0]=='placementRestored' for filename in sys.argv[4:]
                            for x in json.load(open(filename))['edgeEnds'])
assert C['wrongWidthAccepted']==0
K=b'\xff\xff\x01\x00\x12\x00moContourChooser_c'
seen=set()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    if d in seen or d not in byKind['placementRestored']:
        continue
    g=byKind['placementRestored'][d]
    chooser=byKind['profileChooserEnd'][d]
    profile=byKind['profileCountedChooser'][d]
    owner=byKind['profileChooserOwner'][d]
    _,_,_,a,m,z,w,dist,face,objectId,form=g
    index=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
    names={(int(n.get('id')),n.get('Name')):n.tag for n in xml(index) if n.get('id') and n.get('Name')}
    for s in f['streams']:
        b,i=s['data'],s['id']
        if s['type']!='Config-N-ResolvedFeatures' or b[face:face+len(FACE)]!=FACE:
            continue
        assert d not in seen
        seen.add(d)
        O,N,flag,R,T0,T,pe=pose(b,face+len(FACE))
        calc=math.dist(T,struct.unpack_from('<3d',b,m+72))
        maximum=max(maximum,calc)
        C['matchPlaneRotationCoefficients']+=struct.unpack_from('<9d',b,m)==R
        C['matchPlaneRotationBits']+=b[m:m+72]==struct.pack('<9d',*R)
        for j,x in enumerate(R):
            if b[m+8*j:m+8*(j+1)]!=struct.pack('<d',x):
                assert x==0 and struct.unpack_from('<d',b,m+8*j)[0]==0
                C['rotationSignedZeroDifferences']+=1
        C['matchPlaneTranslationBits']+=b[m+72:m+96]==struct.pack('<3d',*T)
        for j,x in enumerate(T):
            p=m+72+8*j
            if b[p:p+8]!=struct.pack('<d',x):
                assert x==0 and struct.unpack_from('<d',b,p)[0]==0
                C['translationSignedZeroDifferences']+=1
        C['matchPlaneTranslation1nm']+=calc<=1e-9
        C['chooserTagAtExactProfileBoundary']+=b[z+14:z+14+len(K)]==K and chooser[3]==z+14
        src=profile[3]+2
        exact=[(p,k,names[k,n]) for p,_,k,n in candidates(b,features_tag(b)) if p==src and (k,n) in names]
        C['independentIndexedOwner']+=exact==[(src,profile[4],'Sketch')]
        C['typedOwnerReference']+=owner[6:] == ['moProfileFeature_c',profile[4],profile[3]] and owner[4]==1
        idx=owner[5]
        C['shiftedOwnerMatches']+=sum(struct.unpack_from('<I',b,owner[3]+4+kk)[0]==idx for kk in (-2,2))
        fromBefore=[x for x in boxes[d] if x[3]<a]
        fromAfter=[x for x in boxes[d] if x[3]>z]
        def payload(x):
            return struct.pack('<4d2I',*x[7],x[8],*x[9])
        choices=[]
        for r in fromAfter:
            matches=[i for i,x in enumerate(fromBefore) if payload(r)==payload(x)]
            C['chooserMatchesOneEarlierBoxByBits']+=len(matches)==1
            if len(matches)==1:
                j=matches[0]
                bx=fromBefore[j]
                C['sameBoxContents']+=b[bx[5]+2:bx[4]]==b[r[5]+2:r[4]]
            choices.append(matches)
        C['sameChooserCount']+=len(fromBefore)==len(fromAfter)==chooser[5]
        C['chooserCopiesPermutation']+=sorted(choices)==[[i] for i in range(len(fromBefore))]
        if choices==[[i] for i in range(len(fromBefore))]:
            C['sameChooserOrder']+=1
        elif choices==[[i] for i in reversed(range(len(fromBefore)))]:
            C['reversedChooserOrder']+=1
        selector=branches[d][0][4]
        expected=[[0]] if len(fromBefore)==1 else [[1],[0]] if selector==100001 else [[0],[1]]
        C['selectorMatchesChooserOrder']+=choices==expected
        C[f'firstSelector.{selector}.n{len(fromBefore)}']+=1
        assert branches[d][-1][-1] is None
        assert all(x[-1]=='moOneContour_c' for x in branches[d][:-1])
        C['placed']+=1
        out.append([d,i,c,face,pe,a,m,z,w,form,dist,
                    chooser[3],chooser[6],profile[3],owner[3],idx,choices,selector])
print(json.dumps(dict(counts=C,rows=sorted(out),maxTranslationError=maximum),indent=2,sort_keys=True))
