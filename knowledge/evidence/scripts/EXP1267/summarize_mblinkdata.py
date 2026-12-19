"""Check closed MBLinkData ranges and count native name matches by corpus."""
import json
import sys
from pathlib import Path


def load(name):
    return json.loads(Path(name).read_text())


original, net, closed = map(load, sys.argv[1:])
assert len(closed) == 8
mapped = {row["sha"]: row for row in closed}
summary = {}
for group, census in (("original", original), ("net", net)):
    meta = census["totals"]
    assert meta["readerErrors"] == 0
    assert meta["empties"] == meta["emptyAllZero"]
    assert census["sixByteLayouts"] == {"0:0": meta["empties"]}
    assert meta["streamFiles"] == len(census["rows"]) + meta["empties"]
    matches = {"A": [0, 0, 0, 0], "B": [0, 0, 0, 0]}
    match_columns = ("nonNullSlots", "pairHits", "nameHits", "uniqueNativeFaceHits")
    pair_hits = dict.fromkeys(("both", "onlyA", "onlyB", "neither"), 0)
    rows = []
    counts = dict.fromkeys(("holders", "names", "documents", "boundedCStrings"), 0)
    shift_totals = {}
    for source in census["rows"]:
        row = mapped.pop(source["sha"])
        main = row["trials"][0]
        native = row["native"]
        assert main["stop"] is None
        assert main["tail"]["kind"] == "moExtObject_c"
        assert row["bytes"] == main["cursor"] == main["tail"]["end"] == source["bytes"]
        assert native["table"]["partitions"] == native["table"]["readable"] == 1
        assert row["pairKeyStructure"]["allNondecreasing"]
        assert main["rootCountWord"] == len(main["pairRanges"]) == main["rootsCompleted"]
        assert main["support"]["holders"] == len(row["bestHolders"]) == 2 * main["rootCountWord"]
        start = 4
        for pair_at, holder_at, a_end, b_end in main["pairRanges"]:
            assert pair_at == start and holder_at == pair_at + 4 and holder_at < a_end < b_end
            start = b_end
        assert start == main["tail"]["start"]
        for h in row["bestHolders"]:
            assert h["word"] == h["children"] and h["nulls"] >= 1
        for trial in row["trials"]:
            if trial["stop"] is None:
                keep = {"countShift": 0, "pairLead": 4, "rootShift": 0, "docTail": 12,
                        "simpleChild": False, "endChild": False}
                assert all(trial["mode"][k] == v for k, v in keep.items()), trial["mode"]
        for name, value in native["pairSideSummary"].items():
            pair_hits[name] += value
        for name, v in native["shiftControls"].items():
            agg = shift_totals.setdefault(name, dict.fromkeys(v, 0))
            for shift, count in v.items():
                agg[shift] += count
        for name in counts:
            counts[name] += main["support"][name]
        for key, current in matches.items():
            for i, col in enumerate(match_columns):
                current[i] += native["sides"][key][col]
        rows.append({
            "sha": row["sha"],
            "saveCode": row["saveCode"],
            "streamBytes": row["bytes"],
            "pairs": main["rootCountWord"],
            "holders": main["support"]["holders"],
            "newNamingObjects": main["support"]["names"],
            "tailStart": main["tail"]["start"],
            "tailBytes": main["tail"]["bytes"],
            "nativeNames": {s: {c: native["sides"][s][c] for c in match_columns} for s in matches},
        })
    assert meta["nonemptyBytes"] == sum(r["streamBytes"] for r in rows)
    summary[group] = {
        "parts": meta["distinctFiles"], "streams": meta["streamFiles"], "empty": meta["empties"],
        "streamBytes": 6 * meta["empties"] + meta["nonemptyBytes"],
        "pairCountsByNameHit": pair_hits,
        **counts, "nativeNames": {s: dict(zip(match_columns, a)) for s, a in matches.items()},
        "nativeControlShifts": shift_totals,
        "nonempty": sorted(rows, key=lambda r: r["sha"]),
    }
assert not mapped
print(json.dumps(summary, indent=2))
