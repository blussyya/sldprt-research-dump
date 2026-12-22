import json, struct
from fractions import Fraction as Q
from pathlib import Path

root=Path(__file__).resolve().parent.parent
a,b,c=(json.loads((root / n / 'proof.json').read_text()) for n in ('EXP2206','EXP2207','EXP2209'))
x,=(m for m in b['witnessModels'] if len(m['varied'])==5)
assert a['edge']==b['edge']==c['edge']==3295 and a['frame']==b['frame']==c['frame']
g=a['literalPeerPoint']
assert b['parameterFraction']==g['parameterFraction'] and c['unconditionalIndependentCellsAdmitOutOfDomain']
p,gap=c['wholeRawAffineTraceUpperAttometres'],g['wholePlanarTraceLowerPicometres']
loss=p+x['upperDistanceAttometres']
floor=(10**6*gap-loss)//10**6
n=next(r for r in json.loads((root/'EXP2208/proof.json').read_text())['results']
       if r['edge']==3295 and r['frame']==a['frame'])
bits=n['edgeWordBinary64']
edge=Q(struct.unpack('>d',bytes.fromhex(bits))[0])
assert Q(floor,10**12)>edge
print(json.dumps(dict(edge=a['edge'],frame=a['frame'],parameterFraction=b['parameterFraction'],
    originalWholeRawAffineLowerPicometres=gap,totalPerturbationUpperAttometres=loss,
    domainAdmittedRawAffineLowerPicometres=floor,comparisonEdgeWordBinary64=bits,
    normalizedPerturbationTested=False,requiresAdmittedPlanarTrimDomain=True),sort_keys=True))
