"""Keep the counted short lists and the unknown repeated tuple separate."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

FIELDS=((0,22,'preambleUnknown'),(22,24,'leadClassTag'),(24,28,'beforeFirstTupleUnknown'),
        (28,60,'firstFourDoublesUnknown'),(60,74,'afterFirstTupleUnknown'),
        (74,76,'baseIndex'),(76,82,'afterBaseUnknown'),(82,84,'baseIndexCopy'),
        (84,92,'beforeShortTagsUnknown'),(92,94,'listOuterShortTag'),(94,96,'listOuterWordUnknown'),
        (96,98,'firstListShortTag'),(98,106,'firstListPrefixUnknown'),(106,110,'firstListCount'),
        (110,118,'beforeFirstListWordsUnknown'),(118,134,'firstListWordsUnknown'),
        (134,140,'firstListShortIndices'),(140,150,'afterFirstListUnknown'),
        (150,152,'secondListShortTag'),(152,160,'secondListPrefixUnknown'),(160,164,'secondListCount'),
        (164,172,'beforeSecondListWordsUnknown'),(172,188,'secondListWordsUnknown'),
        (188,208,'secondListShortIndices'),(208,222,'afterSecondListUnknown'),
        (222,224,'leadClassTagCopy'),(224,228,'beforeTupleCopyUnknown'),(228,260,'fourDoubleCopyUnknown'),
        (260,274,'afterTupleCopyUnknown'),(274,276,'baseIndexLastCopy'))


def main(source,destination):
    proof=json.loads(lzma.decompress(source.read_bytes()))
    counts=Counter()
    rows=[]
    assert len(proof['rows'])==proof['counts']['fullIndexStep']==150
    for r in proof['rows']:
        a,z=r['at'],r['end']
        assert z-a in (375,379) and r['baseCopies'] and r['sameFourWords'] and not any(r['tupleShifts'])
        spans=[]
        for lo,hi,part in (*FIELDS,(276,z-a,'lastFieldsUnknown')):
            label='legacyRevolveLocalLists.'+part
            spans.append((a+lo,a+hi,label))
            counts[label]+=hi-lo
        rows.append((r['file'],r['stream'],r['code'],a,z,spans))
    destination.write_text(json.dumps(dict(spanBytes=counts,rows=rows),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(counts.values()),sum(n for k,n in counts.items() if k.endswith('Unknown')))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
