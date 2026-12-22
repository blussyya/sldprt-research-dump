from pathlib import Path
import sys

c,s=(Path(p).read_text() for p in sys.argv[1:])
a='def plane(x):'
b="        if B is None:out.append(record);continue"
assert c.count(a)==c.count(b)==1
c=c.replace(a,s+'\n'+a)
c=c.replace(b,"        chartComparisons.append([h, f['expandedDigest'], e, ct[0], pt[0], compare_chart(y,x,C,E), record['cylindricalTrimVsOrderedFIN'], record['edgeToleranceWord'], record['vertexWords']])\n"+b)
c=c.replace('out=[]\nfor f','out=[]; chartComparisons=[]\nfor f',1)
print(c)
print("assert len(chartComparisons)==4\nprint(json.dumps(chartComparisons,separators=(',',':')))")
