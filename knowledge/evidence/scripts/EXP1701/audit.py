from collections import Counter
from fractions import Fraction as F
import json
from math import isqrt
import lzma
import runpy
import sys
import io
from contextlib import redirect_stdout

old_stdin=sys.stdin
sys.stdin=io.StringIO('[]')
with redirect_stdout(io.StringIO()):
    prior=runpy.run_path(sys.argv[1])
sys.stdin=old_stdin
vv,dot,sub,cross,sgn=map(prior.get,('vv','dot','sub','cross','sign'))

with lzma.open(sys.argv[2],'rt') as f:
    ref=json.load(f)
prior_frames={(f['h'],f['stream'],f['frame']):f for f in ref['frames']}
totals=Counter()
endpoint_counts=Counter()
interval_counts=Counter()
scoped=[]
for f in json.load(sys.stdin):
    key=(f['h'],f['stream'],f['frame'])
    old=prior_frames.pop(key)
    assert all(f[k]==old[k] for k in ('expandedDigest','streamDigest','offsets','bytes','config','code'))
    assert len(f['data'])==len(old['rows'])
    rows=[]
    for r,prev in zip(f['data'],old['rows']):
        assert all(r[k]==prev[k] for k in ('edge','edgeId','trim','line','body','faceIds','finOrder'))
        assert r['status']=='bound' and 'directionExactlyUnit' in prev
        fields=r['slots']
        assert prev['fieldOffsets']=={k:[q['start'],q['end']] for k,q in fields.items()}
        S={k:vv(z) for k,z in fields.items()}
        V=[vv(z['xyz']) for z in r['endpoints']]
        o,d=S['lineOrigin'],S['lineDirection']
        q=dot(d,d)
        assert q>0 and prev['directionExactlyUnit']==(q==1)
        totals['allRecords']+=1
        if q==1:
            continue
        totals['nonunitRecords']+=1
        rat_norm=isqrt(q.numerator)**2==q.numerator and isqrt(q.denominator)**2==q.denominator
        totals['rationalDirectionNorm']+=rat_norm
        totals['irrationalDirectionNorm']+=not rat_norm
        T=[S['trim1'],S['trim2']]
        t,u=S['param1'][0],S['param2'][0]
        assert t!=u and None not in T and None not in V
        sense=1 if r['trimSense']==r['lineSense'] else -1
        assert sgn(u-t)==sense and prev['parameterOrderAgreesSenses'] and prev['actualVertexOrderAgreesSenses']
        def cmp(w,v):
            along=dot(w,d)
            collinear=not any(cross(w,d))
            signed=sgn(along)==sgn(v)
            correct_length=dot(w,w)==v*v
            exact_origin=not any(w)
            match=collinear and signed and correct_length
            projection=(along*along==v*v*q and signed)
            assert match==(collinear and projection)
            if not v:
                assert match==exact_origin
            return {'collinear':collinear,'correctSign':signed,'exactLengthSquared':correct_length,
                    'exactProjectionOnly':projection,'parameterZero':not v,'pointAtOrigin':exact_origin,'match':match}
        checks={}
        for label,pts in [('trim',T),('vertex',V)]:
            result=[cmp(sub(p,o),v) for p,v in zip(pts,(t,u))]
            reversedEnd=[cmp(sub(p,o),v) for p,v in zip(pts[::-1],(t,u))]
            flipped=[cmp(sub(p,o),-v) for p,v in zip(pts,(t,u))]
            span=sub(pts[1],pts[0])
            sequence=cmp(span,u-t)
            wrong=cmp(span,t-u)
            assert not(sequence['match'] and wrong['match'])
            assert not all(x['match'] for x in result) or sequence['match']
            for j,x in enumerate(result):
                if x['match'] and not x['parameterZero']:
                    assert not flipped[j]['match']
                if not rat_norm and not x['parameterZero']:
                    assert not x['match']
                endpoint_counts[(label,'uses')]+=1
                for k,v in x.items():
                    endpoint_counts[(label,k)]+=int(v)
                endpoint_counts[(label,'negatedParameterMatches')]+=int(flipped[j]['match'])
                endpoint_counts[(label,'reversedPointOrderMatches')]+=int(reversedEnd[j]['match'])
            for k,v in sequence.items():
                interval_counts[(label,k)]+=int(v)
            interval_counts[(label,'oppositeSignedSpanMatches')]+=int(wrong['match'])
            interval_counts[(label,'bothEndpoints')]+=all(x['match'] for x in result)
            checks[label]={'endpoints':result,'span':sequence,'reversedSpan':wrong['match'],
                           'reversedPointOrderMatches':[x['match'] for x in reversedEnd],
                           'negatedParameterMatches':[x['match'] for x in flipped]}
        all_exact=all(x['match'] for z in checks.values() for x in z['endpoints'])
        totals['allFourEndpointsMatch']+=all_exact
        if all_exact:
            assert all(z['span']['match'] for z in checks.values())
        rows.append({k:prev[k] for k in ('edge','edgeId','trim','line','body','faceIds','finOrder','fieldOffsets','actualEndpointWords')}
                    |{'checks':checks,'sourceParametersHaveCorrectSense':True,'directionNormIsRational':rat_norm,'finiteNormalizedTrimExact':all_exact})
    if rows:
        scoped.append({k:f[k] for k in ('h','stream','frame','config','code','offsets','bytes','expandedDigest','streamDigest')}|{'rows':rows})
assert not prior_frames and totals['allRecords']==1394 and totals['nonunitRecords']==949
print(json.dumps({'totals':totals,'endpointCounts':[[*k,v] for k,v in sorted(endpoint_counts.items())],
                  'intervalCounts':[[*k,v] for k,v in sorted(interval_counts.items())],'frames':scoped},sort_keys=True,separators=(',',':')))
