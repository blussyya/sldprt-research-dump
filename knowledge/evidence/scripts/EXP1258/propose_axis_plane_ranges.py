"""Account for the two axis records and the independently checked plane pose."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

FIELDS=((0,112,'beforePlaneMarkerUnknown'),(112,136,'worldBoxCorner'),
        (136,146,'beforePlaneTagUnknown'),(146,148,'planePoseShortTag'),
        (148,172,'planeOriginMetres'),(172,196,'planeNormalXYZ'),(196,197,'rotationPresent'),
        (197,269,'rotation'),(269,293,'worldToLocalTranslationMetres'),(293,301,'unitScale'),
        (301,302,'limitSeparatorUnknown'),(302,334,'savedLimitsMetres'),
        (334,412,'beforeFirstAxisIdentityUnknown'),(412,416,'firstAxisFeatureId'),
        (416,486,'beforeFirstAxisGeometryUnknown'),(486,510,'firstAxisStartMetres'),
        (510,534,'firstAxisDirectionXYZ'),(534,626,'betweenAxesUnknown'),
        (626,630,'secondAxisFeatureId'),(630,700,'beforeSecondAxisGeometryUnknown'),
        (700,724,'secondAxisStartMetres'),(724,748,'secondAxisDirectionXYZ'),
        (748,839,'beforeSketchNodeUnknown'))


def main(source,destination):
    proof=json.loads(lzma.decompress(source.read_bytes()))
    counts=Counter()
    rows=[]
    assert len(proof['rows'])==proof['counts']['rotationFromAxes']==50
    for r in proof['rows']:
        a,z=r['at'],r['end']
        assert z-a==839 and all(r['planeBits']) and r['limitBits'] and all(r['axisStartBits'])
        assert r['axisDirectionResidual']<=1e-12 and not any(x for q in r['shifted'] for x in q)
        spans=[]
        for lo,hi,name in FIELDS:
            label='axisDefinedLegacyPlane.'+name
            spans.append((a+lo,a+hi,label))
            counts[label]+=hi-lo
        rows.append((r['file'],r['stream'],r['code'],a,z,spans))
    destination.write_text(json.dumps(dict(spanBytes=counts,rows=rows),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(counts.values()),sum(n for k,n in counts.items() if k.endswith('Unknown')))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
