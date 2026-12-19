"""Map fields checked after the old copied native name."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

FIELDS=((0,74,'zeroPrefixUnknown'),(74,78,'forwardFeatureId'),(78,82,'afterTargetUnknown'),
        (82,86,'configurationId'),(86,90,'beforeMarkersUnknown'),(90,102,'markerWordsUnknown'),
        (102,106,'savedFormatCode'),(106,118,'afterMarkersUnknown'),(118,122,'shortTagPair'))


def run(source,out):
    packet=json.loads(lzma.decompress(source.read_bytes()))
    counts=Counter()
    rows=[]
    assert len(packet['rows'])==packet['counts']['sameExp1160Type83']==packet['counts']['sameExp1195Target']==75
    for q in packet['rows']:
        a,z=q['at'],q['end']
        assert z-a==122 and q['code']==9000 and q['distance']>0
        patch=[]
        for lo,hi,label in FIELDS:
            role='forwardNativeNameTail.'+label
            patch.append((a+lo,a+hi,role))
            counts[role]+=hi-lo
        rows.append((q['file'],q['stream'],q['code'],a,z,patch))
    out.write_text(json.dumps(dict(spanBytes=counts,rows=rows),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(counts.values()),sum(n for k,n in counts.items() if k.endswith('Unknown')))

if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
