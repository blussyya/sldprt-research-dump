"""Reuse the EXP-1226 geometry check on compiled left-side operands."""
from collections import Counter
import json
import sys

from check_lhs import E, check, config, net, original

F = E / "EXP1226" / "check_embedded_dimension_slots.py"
ns = dict(__file__=str(F))
source = F.read_text().split("mode=sys.argv[1]")[0]
old = "value=struct.unpack_from('<d',b,start+8)[0]"
assert source.count(old) == 1
exec(source.replace(old, "value=struct.unpack_from('<d',b,q['valuePos'])[0]"), ns)


class Output:
    def write_text(self, encoded):
        result = json.loads(encoded)
        total = Counter()
        for row in result["rows"]:
            candidates = row["candidates"]
            O = [c for c in candidates if c["namedValueExact"] and c["geometryTypes"]]
            if O:
                assert len(O) == 1
                total["lastCandidateMatches"] += candidates[-1] == O[0]
                total["firstCandidateMatches"] += candidates[0] == O[0]
            else:
                total["missingNameValueGeometry"] += 1
        print(json.dumps(dict(counts=total, evidence=result), sort_keys=True, separators=(",", ":")))


mode, root, maps, path, known, w = config()
if mode == "original":
    Q = check(original(root, maps), known, w)
    ns["run"](original(root, maps), Q, Output())
else:
    with open(path[0]) as source:
        Q = check(net(source), known, w)
    with open(path[0]) as source:
        ns["run"](net(source), Q, Output())
