"""Check five proper cut keys, spline image identities and cylinder refusals."""
from fractions import Fraction as F
import json
import lzma
import sys

P=json.load(lzma.open(sys.argv[1],'rt'))
assert {p['edge'] for p in P}=={892,934,2306,2307,1419}
for p in P:
    c=p['cylinderProof']
    assert c['exactCylinderSpanCount']==0 and not c['exactCylinderOnAllSpans']
    assert c['cylinderDistanceUpperZm']>=c['nonzeroWitnessLowerZm']>0
    assert F(*c['witnessSquaredRadiusMinusLiteralRadiusSquared'])
    if p['edge']==1419:
        assert not p['splineBoundaries']
        s=p['splineImageIdentity']
        assert s['actualCutStrictlyInsideBoundaryImage'] and s['higherDegreeStartPreservedByBracket']
        assert not s['identicalParameterizationClaimed']
        assert c['occupiedSpans']==1 and c['outerBoundsRetainIsolatedRoot']
        assert p['splineSurface']==3122 and p['cylinderSurface']==3184
    else:
        assert c['occupiedSpans']==114 and not c['outerBoundsRetainIsolatedRoot']
        s,=p['splineBoundaries']
        assert s['sameHomogeneousControls']==257 and s['knotsAndMultiplicitiesExact']
        assert s['fixedAxis']=='u'
        assert p['splineSurface']==(1078 if p['edge'] in (892,2307) else 1076) and p['cylinderSurface']==78
        assert s['domainEnd']==('upper' if p['edge'] in (892,2307) else 'lower')
print(json.dumps([{k:p[k]for k in ('edge','config','rawCylinder','rawSpline','body','splineSurface','cylinderSurface')}
                 |{k:p['cylinderProof'][k]for k in ('occupiedSpans','cylinderDistanceUpperZm','nonzeroWitnessLowerZm')}
                 for p in P],sort_keys=True,indent=1))
