from collections import Counter
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
file=S/'EXP2130/check.py'
exec(compile(file.read_text().split('source=json.load(sys.stdin)',1)[0],str(file),'exec'),globals())
source=json.load(sys.stdin)
old=json.loads(lzma.open(S/'EXP2130/proof.json.xz').read())
before={(q['h'],q['face'],q['fin'],q['point']):q for q in old['ownedApex']}

C=Counter();out=[];db=[];minimumBins=[];extraBins=[]
for f in source:
    for p in f.get('apex',[]):
        key=(f['h'],p['face'],p['fin'],p['point'])
        v=before.pop(key)
        assert (v['streamHash'],v['frameHash'],v['body'],v['loop'])==(f['stream'],f['expanded'],p['body'],p['loop'])
        slots=p['precision']
        for k in ('vertex','face'):
            a=slots[k]
            assert isinstance(a['at'],int) and a['bits']=='c2bc928f996e0000'
            C[k+'EncodedNull']+=1
        B=slots['body']
        assert isinstance(B['at'],int) and B['bits']=='3e45798ee2308c3a'
        limit,=words(B['bits'])
        C['positiveLiteralBODYResolution']+=1
        row=dict(ids=key,frame=f['expanded'],classification=v['classification'],
                 precisionOffsets={k:q['at']for k,q in slots.items()})
        if v['classification']=='frameRefused':
            C['notEvaluated']+=1
            out.append(row);continue
        g=p['geom'];O=words(g['pvec']);A=words(g['axis']);actual=words(p['xyz'])
        ra,=words(g['radius']);si,=words(g['sin_half_angle']);co,=words(g['cos_half_angle'])
        assert dot(A,A)==1 and si!=0
        h=-ra*co/si
        apex=add(O,scale(A,h));d=sub(actual,apex);d2=dot(d,d)
        off=sub(actual,O); axial=dot(off,A)-h;rad=cross(off,A)
        assert d2==dot(rad,rad)+axial*axial
        near=[]
        for q in apex:
            z=float(q);f0=F(z)
            a,b=F(math.nextafter(z,-math.inf)),F(math.nextafter(z,math.inf))
            assert (a+f0)/2<=q<=(b+f0)/2
            near.append(f0)
        closest=sub(tuple(near),apex); closest2=dot(closest,closest)
        assert d2>=closest2 and to_bin(d2)==v['distanceSquaredDyadicBin']
        C['evaluated']+=1
        C['exactSavedApex']+=d2==0
        C['actualDistanceBelowLiteralBODYResolution']+=d2<limit*limit
        C['actualDistanceMeetsOrExceedsLiteralBODYResolution']+=d2>=limit*limit
        if d2:
            db.append(to_bin(d2));minimumBins.append(to_bin(closest2))
            assert v['classification']=='nonDyadic' and closest2
            C['nonExactAtMinimumBinary64Distance']+=d2==closest2
            C['nonExactBeyondMinimumBinary64Distance']+=d2>closest2
            C['savedWordsEqualComponentwiseNearest']+=tuple(near)==actual
            if d2>closest2:extraBins.append(to_bin(d2-closest2))
        out.append(dict(row,actualSquaredMetreBin=to_bin(d2),minimumBinary64SquaredMetreBin=to_bin(closest2),
                        excessSquaredMetreBin=to_bin(d2-closest2),belowLiteralBODYResolution=d2<limit*limit,
                        nearestTupleEqualsRealSaved=tuple(near)==actual))
assert not before and C['evaluated']==734 and C['vertexEncodedNull']==C['faceEncodedNull']==778
print(json.dumps(dict(counts=C,actualDistanceBins=[min(db)//2,max(db)//2],
                    minimumBinary64DistanceBins=[min(minimumBins)//2,max(minimumBins)//2],
                    positiveExcessSquaredDistanceBins=[min(extraBins),max(extraBins)],
                    rows=out),sort_keys=True,separators=(',',':')))
