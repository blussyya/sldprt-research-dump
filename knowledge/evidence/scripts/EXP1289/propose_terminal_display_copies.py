"""Place only the bounded footer and exact appearance-copy intervals."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys


def main(proof,out):
    r=json.loads(lzma.decompress(proof.read_bytes()) if proof.suffix=='.xz' else proof.read_bytes())
    proposed=[]
    B=Counter()
    for h,i,j,c,k,footer,copies in r['rows']:
        seq=[]
        def add(a,z,label):
            if a<z:
                seq.append((a,z,'terminalDisplay.'+label,'outside'))
                B['terminalDisplay.'+label]+=z-a
        if footer:
            a,z=footer
            assert z-a==8
            add(a,a+4,'smallContextWordUnknown')
            add(a+4,z,'zeroWordUnknown')
        for a,z,orig,cstrings,modes in copies:
            assert orig
            t=a
            exact=[(a+h,'copiedEmptyCString')for h in cstrings]+[(a+h,'copiedMode')for h in modes]
            for p,label in sorted(exact):
                assert t<=p<p+4<=z
                add(t,p,'settingsCopyUnknown')
                add(p,p+4,label)
                t=p+4
            add(t,z,'settingsCopyUnknown')
        seq.sort()
        assert all(a[1]<=z[0]for a,z in zip(seq,seq[1:]))
        if seq:
            proposed.append([h,i,j,seq])
    report=dict(byLabel=B,refined={},rows=proposed)
    out.write_text(json.dumps(report,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(B,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
