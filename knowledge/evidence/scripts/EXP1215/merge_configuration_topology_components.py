"""Locate configuration component headers and fixed fields."""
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
    desired=defaultdict(set)
    for r in rows:
        h,i = r["h"],r["stream"]
        first,a,w,q = (r[k] for k in ("start","at","width","reference"))
        assert r["lo"] <= first <= a-2 and a+w+2+r["separator"] == q

        def mark(x, z, label):
            if x<z:
                desired[h[:8],i,None].add((x,z,"configurationTopologyComponent."+label,1215,("outside",)))

        mark(first,a-2,"literalClass" if r["outer"]=="literal" else "outerShortTag")
        mark(a-2,a,"innerShortTag")
        mark(a,a+2,"twoWordUnknown")
        mark(a+2,a+6,"firstWordUnknown")
        mark(a+6,a+7,"zeroByteUnknown")
        mark(a+7,a+15,"twoWordsUnknown")
        mark(a+15,a+19,"zeroBodyWordUnknown")
        for b in range(19,43,4):
            label = "flagUnknown" if b in (23,31) else "zeroWordUnknown"
            mark(a+b,a+b+4,label)
        if w>=67:
            mark(a+43,a+59,"allFFMarker")
            mark(a+59,a+min(w,79),"extensionZerosUnknown")
            if w>=83:
                mark(a+79,a+83,"releaseCode" if r["release"]==r["code"] else "releaseWordUnknown")
        mark(a+w,q-2,"optionalZeroSeparator")
        mark(q-2,q,"referenceShortTag")

    ledger = {(h, i): r for h, i, r in read(186, "ledger")}
    deltas = [{(h, i, j): r for h, i, j, r in checked(n, "delta") if j is None}
              for n in ATLAS_DELTAS if n != 1215]
    by_label = Counter()
    conflicts = defaultdict(Counter)
    patched = []
    for h, (_, _, _, _, streams) in read(186, "atlas").items():
        for i, (kind, size, _) in enumerate(streams):
            key = h[:8], i, None
            spans = desired.pop(key, ())
            if not spans:
                continue
            assert kind == "Config-N"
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
    assert not desired and sum(by_label.values()) == sum(r["reference"]-r["start"] for r in rows)
    prior = json.loads((BASE / "EXP1211" / "counts.json").read_text())
    n = sum(by_label.values())
    unknown = sum(w for k, w in by_label.items() if labelled_unknown(k))
    previous = ("remainingDownstreamIdData", "remainingCMgr", "remainingVisualStates", "remainingCnfgObjs",
                "remainingOleItems", "remainingConfigN", "remainingCAMStream", "expandedExplicitUnknown")
    status = {k: prior[k] for k in previous}
    status.update(deltaSHA256=write(output,sorted(patched)), byLabel=by_label, newExtractedBytes=n,
                  newExplicitUnknownBytes=unknown, conflicts=conflicts,
                  extractedExplicitUnknown=prior["extractedExplicitUnknown"]+unknown,
                  remainingResolvedFeatures=prior["remainingResolvedFeatures"],
                  remainingConfigN=prior["remainingConfigN"]-n,
                  remainingBytes=dict(extracted=prior["remainingBytes"]["extracted"]-n,
                                      expanded=prior["remainingBytes"]["expanded"]))
    print(json.dumps(status,sort_keys=True,indent=2))


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
