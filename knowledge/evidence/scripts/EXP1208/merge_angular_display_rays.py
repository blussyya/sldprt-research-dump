"""Locate the checked angular display fields without assigning the opaque tails."""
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
        start, end = row["start"], row["end"]
        assert end-start == 298 and row["unit"] and row["axisInXY"] and row["minusOne"]
        assert row["centreCopiesByBits"]

        def mark(a, b, label):
            desired[row["file"][:8], row["stream"], None].add(
                (start+a, start+b, "angularDisplayTail."+label, 1208, ("outside",))
            )

        mark(0, 24, "unitDirectionUnknownRole")
        mark(24, 32, "fractionUnknown")
        mark(32, 48, "twoF64Unknown")
        mark(48, 56, "minusOneUnknown")
        if row["rayAngleMatches"]:
            mark(56, 80, "firstRayEndpointMetres")
            mark(80, 104, "commonRayCentreMetres")
            mark(104, 128, "secondRayEndpointMetres")
            mark(128, 152, "commonRayCentreCopyMetres")
        elif row["chordMatches"] and row["nonzeroChord"]:
            mark(56, 80, "firstChordEndpointMetres")
            mark(80, 104, "firstSharedPointUnknown")
            mark(104, 128, "secondChordEndpointMetres")
            mark(128, 152, "secondSharedPointUnknown")
        else:
            mark(56, 152, "fourTriplesUnknownRole")
        mark(152, 274, "middleBytesUnknown")
        if row["angleCopyBits"]:
            mark(274, 282, "angleCopyRadians")
        elif row["chordMatches"] and row["nonzeroChord"]:
            mark(274, 282, "chordLengthMetres")
        else:
            mark(274, 282, "scalarUnknown")
        mark(282, 298, "trailingFieldsUnknown")

    ledger = {(h, i): r for h, i, r in read(186, "ledger")}
    deltas = [{(h, i, j): r for h, i, j, r in checked(n, "delta") if j is None}
              for n in ATLAS_DELTAS if n != 1208]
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
    assert not desired and sum(by_label.values()) == 298 * len(rows)
    prior = json.loads((BASE / "EXP1202" / "counts.json").read_text())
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
