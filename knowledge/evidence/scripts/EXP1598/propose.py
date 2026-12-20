"""Map the two exact native endpoint copies, not the surrounding operand."""
import json
import sys

out=[]
for r in json.load(open(sys.argv[1])):
    good=[q for q in r['matched']if q['bitExact']]
    if not good:
        continue
    assert len({(p['section'],p['state'])for p in good})==1
    assert not r['shiftedOwnerMatches'] and not r['shiftedOtherMatches']
    a=r['at']
    for d,key in [(0,'first'),(24,'second')]:
        out.append([r['file'],r['stream'],a+d,a+d+24,
            'extrusionOperand.'+key+'NativeEdgeEndpointMetresF64'])
assert len(out)==34 and sum(z-a for h,i,a,z,k in out)==816
print(json.dumps(sorted(out),separators=(',',':')))
