from collections import Counter
from hashlib import sha256
import json
import sys

q=json.load(sys.stdin)
r=q['hits']
strict=[x for x in r if x[9] and x[10] and x[11] and not x[12] and not x[13] and not any(v for _,v in x[14]) and not x[15]]
assert len(strict)==166 and len(r)==576 and len(q['scope'])==150
assert len({x[0] for x in strict})==1 and len({x[-1] for x in q['profileSignatures']})==15
print(json.dumps({'counts':q['counts'],'refusals':q['refusals'],'eligibleCases':len(strict),
    'files':sorted({x[0] for x in strict}),'profileSignatures':q['profileSignatures'],
    'supportOrders':Counter(x[6] for x in strict),'shiftedControls':sum(len(x[14]) for x in strict),
    'proofDigest':sha256(json.dumps(q,separators=(',',':'),sort_keys=True).encode()).hexdigest()},
    separators=(',',':'),sort_keys=True))
