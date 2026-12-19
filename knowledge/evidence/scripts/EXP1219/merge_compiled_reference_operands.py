"""Add independently checked reference operands and reachable tokens."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE = Path(__file__).resolve().parent.parent


def ranges(path):
    desired = defaultdict(set)
    for r in json.loads(lzma.decompress(path.read_bytes()))["rows"]:
        if not any(q["kind"] in ("dimension", "property") for q in r["spans"]):
            continue
        key = (r["file"][:8], r["stream"], None)

        def mark(a, z, label):
            assert a <= z
            if a < z:
                desired[key].add((a, z, "compiledOperand." + label, 1219, ("outside",)))

        for q in r["spans"]:
            a, t, z, kind = q["at"], q["text"], q["end"], q["kind"]
            if kind == "footer":
                mark(a, t, "fullSidePrefixUnknown")
                mark(t, z, "fullSideText")
                continue
            tag = q["tag"]
            assert tag == a + 16 and tag < t < z
            mark(a, a + 4, "tokenMarker")
            mark(a + 4, tag, "tokenPrefixUnknown")
            if kind == "numericOrOperator":
                mark(tag, t, "numericOrOperatorClass")
                mark(t, z, "numericOrOperatorText")
            else:
                b = q["body"]
                assert tag < b < t
                if kind == "dimension":
                    assert q["valueAt"] == b + 6
                    mark(tag, b, "dimensionClass")
                    mark(b, b + 6, "dimensionPrefixUnknown")
                    mark(b + 6, b + 14, "dimensionValueF64")
                    mark(b + 14, t, "dimensionBodyUnknown")
                    mark(t, z, "dimensionReferenceText")
                else:
                    assert kind == "property"
                    s, e = q["scopeStart"], q["scopeEnd"]
                    assert b < s < e <= t
                    mark(tag, b, "propertyClass")
                    mark(b, s, "propertyPrefixUnknown")
                    mark(s, e, "propertyFirstTextUnknown")
                    mark(e, t, "propertyBridgeUnknown")
                    mark(t, z, "propertyReferenceText")
    return desired


def main(path, output):
    desired = ranges(path)
    ledger = {(h, i): r for h, i, r in read(186, "ledger")}
    deltas = [{(h, i, j): r for h, i, j, r in checked(n, "delta") if j is None}
              for n in ATLAS_DELTAS if n != 1219]
    by_label = Counter()
    conflicts = defaultdict(Counter)
    patched = []
    for h, (_, _, _, _, streams) in read(186, "atlas").items():
        for i, (kind, size, _) in enumerate(streams):
            key = (h[:8], i, None)
            spans = desired.pop(key, ())
            if not spans:
                continue
            assert kind == "Config-N"
            assert all(a[1] <= b[0] for a, b in zip(sorted(spans), sorted(spans)[1:]))
            cur = ledger[h[:8], i]
            for delta in deltas:
                if patch := delta.get(key):
                    cur = merge(cur, patch, size)
            added = plan(cur, spans, conflicts)
            if added:
                patched.append([*key, added])
            for start, end, field, _, previous in added:
                assert previous == "outside"
                by_label[field] += end - start
    assert not desired
    status = json.loads((BASE / "EXP1217" / "counts.json").read_text())
    n = sum(by_label.values())
    unknown = sum(w for k, w in by_label.items() if labelled_unknown(k))
    status.update(deltaSHA256=write(output, sorted(patched)), byLabel=by_label,
                  newExtractedBytes=n, newExplicitUnknownBytes=unknown, conflicts=conflicts)
    status["extractedExplicitUnknown"] += unknown
    status["remainingConfigN"] -= n
    status["remainingBytes"]["extracted"] -= n
    print(json.dumps(status, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
