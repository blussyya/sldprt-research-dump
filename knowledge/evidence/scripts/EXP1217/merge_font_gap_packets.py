"""Locate checked style packet fields without assigning their purpose."""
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
        h,i = r["file"],r["stream"]

        def mark(x, z, label):
            if x<z:
                desired[h[:8],i,None].add((x,z,"fontGapPacket."+label,1217,("outside",)))

        for a,z,k,*rest in r["uses"]:
            assert r["left"] <= a < z <= r["right"]
            if k=="twoWordScalarPairs":
                assert z-a==12 and rest[0]<=2 and rest[1]<=2 and rest[2]==0
                mark(a,a+2,"firstModeUnknown")
                mark(a+2,a+6,"firstMinusOneF32Unknown")
                mark(a+6,a+8,"secondModeUnknown")
                mark(a+8,z,"secondMinusOneF32Unknown")
            else:
                assert k in ("fixedPacket17","fixedPacket19") and z-a in (17,19)
                body=z-17
                mark(a,body,"optionalZeroU16Unknown")
                mark(body,body+4,"threeWordUnknown")
                mark(body+4,body+8,"minusOneI32Unknown")
                mark(body+8,body+16,"twoZeroU32Unknown")
                mark(body+16,z,"oneByteUnknown")

    ledger = {(h, i): r for h, i, r in read(186, "ledger")}
    deltas = [{(h, i, j): r for h, i, j, r in checked(n, "delta") if j is None}
              for n in ATLAS_DELTAS if n != 1217]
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
    assert not desired and sum(by_label.values()) == sum(z-a for r in rows for a,z,*rest in r["uses"])
    prior = json.loads((BASE / "EXP1215" / "counts.json").read_text())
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
