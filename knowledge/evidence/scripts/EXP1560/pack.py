"""Retain redacted measurements for the saved radial-slot and midpoint variants."""
from collections import Counter
import json
import sys

C=Counter()
out=[]
EPS=1e-9
for q in json.load(sys.stdin):
    w=q['ruleWitness']
    flag=w['modeFlag']
    full=q['fullTurn']
    choice=w['controlChoice']
    shifted=sum(v is not None and v<=EPS for v in w['shiftedRadial'])
    midpoint=(full and w['displacedMidpoint'] and abs(w['tailDistanceCentre']-.0005)<=1e-12
              and w["midpointFingerprint"])
    if midpoint:
        branch='displacedMidpoint'
        err=w['midpointRayError']
        C['midpointPositionBits']+=all(w['midpointBits'])
        C['midpointRayBits']+=w['midpointRayBits']
        C['midpointShift']+=sum(x<=EPS for x in w['shiftedMid'])
        controls=dict(midpointErrorsMetres=w['midErrs'],
                      midpointShiftedErrorsMetres=w['shiftedMid'],
                      midpointPositionBits=all(w['midpointBits']),
                      rayExactBits=w['midpointRayBits'])
    else:
        branch='signedFirstCoefficient' if not full and flag==0 else 'secondCoefficient'
        err=choice
        C[branch+'Shift']+=shifted
        other=w['yRadial'][1] if branch=='signedFirstCoefficient' else w['xRadial'][1]
        C[branch+'WrongMode']+=other<=EPS
        C['displacedOtherShape']+=full and w['displacedMidpoint']
        controls=dict(signedFirstErrorMetres=w['xRadial'][1],secondErrorMetres=w['yRadial'][1],
                      shiftedErrorsMetres=w['shiftedRadial'])
    ok=err is not None and err<=EPS
    C['records']+=1
    C['fullTurn' if full else 'nonFullTurn']+=1
    C[branch+'Compared']+=1
    C[branch+'Pass']+=ok
    C['usable']+=ok
    out.append(dict(file=q['h'],stream=q['i'],code=q['c'],start=q['start'],earlier=q['earlier'],
        fullTurn=full,mode=q['mode'],flagAt=q['at']-5,flag=flag,firstAt=[q['at']+48,q['at']+64],
        secondAt=[q['at']+56,q['at']+72],midpointAt=q['earlier']+152,branch=branch,
        earlierDirectionTest=q['result'],reconstructedErrorMetres=err,controls=controls))
print(json.dumps(dict(mode=sys.argv[1],counts=C,rows=out),sort_keys=True,separators=(',',':')))
