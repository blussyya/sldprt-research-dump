"""Record field ranges without publishing model positions."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys


def main(source, output, proof):
    q=json.loads(source.read_text())
    counts=Counter()
    fields=[]
    forms=Counter()
    def add(h,i,a,z,role):
        assert a<z
        fields.append([h[:8],i,a,z,'configCurvaturePlane.'+role])
    for s in q['rows']:
        h,i=s['file'],s['stream']
        a,b,p=s['at'],s['body'],s['plan']
        assert p-b in (48,52)
        counts['curvatureRecords']+=1
        counts['validHeadClock']+=700_000_000<s['normalTime']<2_200_000_000
        counts['validHighLowClock']+=700_000_000<s['swappedTime']<2_200_000_000
        counts['validShiftedClock']+=sum(700_000_000<v<2_200_000_000 for v in s['clockShifts'])
        add(h,i,a,b,'literalCurvatureClass')
        add(h,i,b,b+40,'fiveCurvatureF64Unknown')
        add(h,i,b+40,b+48,'clockHighLow')
        if p-b==52:
            add(h,i,b+48,p,'legacyTrailingWordUnknown')
        a,z=s['planeBody'],s['planeEnd']
        add(h,i,p,a,'literalPlaneSettingsClass')
        forms[str(s['planeLength'])]+=1
        if not s['planeSizes']:
            continue
        counts['planeDefaultPrefixes']+=1
        add(h,i,a,a+25,'planePrefixWordsUnknown')
        add(h,i,a+25,a+73,'sixPlaneF64Unknown')
        if s['planeTail'] and s['planeTail'][0:2]==[1000.,1e-8] and s['planeTail'][2] in (1,2):
            counts['floatPairCopies']+=1
            add(h,i,a+129,a+149,'planeFloatPairAndModeUnknown')
        if s['alternatingWords']:
            counts['alternatingWordPairs']+=1
            add(h,i,a+151,a+159,'alternatingBitPatterns')
    output.write_text(json.dumps(dict(counts=counts,planeWidths=forms,clockEvidence={k:v for k,v in q['counts'].items() if not k.startswith('planeSizes:')}),indent=1,sort_keys=True)+'\n')
    proof.write_bytes(lzma.compress(json.dumps(sorted(fields),separators=(',',':')).encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
