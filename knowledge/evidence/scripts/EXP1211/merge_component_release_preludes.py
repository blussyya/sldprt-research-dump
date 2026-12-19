"""Locate compact and extended release preludes without assigning the scalar."""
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
    for h, i, code, low, end, width, release in rows:
        assert width in (16, 88) and low <= end-width and 0 < release <= code
        start=end-width

        def mark(a, b, label):
            desired[h[:8], i, None].add(
                (start+a, start+b, "componentReleasePrelude."+label, 1211, ("outside",))
            )

        mark(0, 4, "releaseCode")
        mark(4, 70 if width==88 else width-2, "zeroWordsUnknown")
        if width==88:
            mark(70, 74, "firstWordUnknown")
            mark(74, 78, "secondWordUnknown")
            mark(78, 86, "positiveF64UnknownRole")
        mark(width-2, width, "outerShortTagUnknown")

    ledger = {(h, i): r for h, i, r in read(186, "ledger")}
    deltas = [{(h, i, j): r for h, i, j, r in checked(n, "delta") if j is None}
              for n in ATLAS_DELTAS if n != 1211]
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
    assert not desired and sum(by_label.values()) == sum(r[5] for r in rows)
    prior = json.loads((BASE / "EXP1209" / "counts.json").read_text())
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
