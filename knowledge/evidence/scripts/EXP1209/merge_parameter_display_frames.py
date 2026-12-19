"""Locate the checked display frame without assigning its coordinate spaces."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE = Path(__file__).resolve().parent.parent


def main(path, output):
    rows = json.loads(lzma.decompress(path.read_bytes()))["rows"]
    desired = defaultdict(set)
    for row in rows:
        start = row["start"]
        assert row["fromStrings"] in (113,115) and row["shiftControlMatches"]==0
        assert row["finiteTranslation"] and row["orthogonalResidual"]<=1e-12

        def mark(a, b, label):
            desired[row["file"][:8], row["stream"], None].add(
                (start+a, start+b, "parameterDisplayFrame."+label, 1209, ("outside",))
            )

        mark(0, 72, "orthonormalAxes3x3")
        mark(72, 96, "affineVectorUnknownRole")
        mark(96, 104, "unitScaleUnknownRole")

    ledger = {(h, i): r for h, i, r in read(186, "ledger")}
    deltas = [{(h, i, j): r for h, i, j, r in checked(n, "delta") if j is None}
              for n in ATLAS_DELTAS if n != 1209]
    by_label = Counter()
    conflicts = defaultdict(Counter)
    patched = []
    for h, (_, _, _, _, streams) in read(186, "atlas").items():
        for i, (kind, size, _) in enumerate(streams):
            key = h[:8], i, None
            spans = desired.pop(key, ())
            if not spans:
                continue
            assert kind == "Config-N-ResolvedFeatures"
            cur = ledger[h[:8], i]
            for delta in deltas:
                if patch := delta.get(key):
                    cur = merge(cur, patch, size)
            added = plan(cur, spans, conflicts)
            if added:
                patched.append([*key, added])
            for start, end, field, _, previous in added:
                assert previous == "outside"
                by_label[field] += end-start
    assert not desired and sum(by_label.values()) == 104 * len(rows)
    prior = json.loads((BASE / "EXP1208" / "counts.json").read_text())
    n = sum(by_label.values())
    unknown = sum(w for k, w in by_label.items() if labelled_unknown(k))
    previous = ("remainingDownstreamIdData", "remainingCMgr", "remainingVisualStates", "remainingCnfgObjs",
                "remainingOleItems", "remainingConfigN", "remainingCAMStream", "expandedExplicitUnknown")
    status = {k: prior[k] for k in previous}
    status.update(deltaSHA256=write(output,sorted(patched)), byLabel=by_label, newExtractedBytes=n,
                  newExplicitUnknownBytes=unknown, conflicts=conflicts,
                  extractedExplicitUnknown=prior["extractedExplicitUnknown"]+unknown,
                  remainingResolvedFeatures=prior["remainingResolvedFeatures"]-n,
                  remainingBytes=dict(extracted=prior["remainingBytes"]["extracted"]-n,
                                      expanded=prior["remainingBytes"]["expanded"]))
    print(json.dumps(status,sort_keys=True,indent=2))


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
