import json
import sys


def main():
    with open(sys.argv[1], encoding="utf-8") as fp:
        census = json.load(fp)
    with open(sys.argv[2], encoding="utf-8") as fp:
        shells = json.load(fp)
    files = {row["h"]: row for row in census["files"]}
    result = {}
    for shell in shells["reports"]:
        if shell["fullOrderedDisplayPositions"] is None:
            continue
        h = shell["file"][:8]
        record = files[h]
        tolerant = record.get("toleranceRows", [])
        measured = sorted([*record["rows"], *tolerant])
        linked = shell["nativeLinkedOrder"]
        same_order = (
            len(measured) == len(linked)
            and all(row[0] == i and row[1] == native for i, (row, native) in enumerate(zip(measured, linked)))
        )
        result[h] = {
            "nativeFaces": len(linked),
            "geometryMatches": len(measured),
            "sameNativeLinkedOrder": same_order,
            "exactPositions": sum(row[6] for row in record["rows"]),
            "nearZeroComponentDifferences": sum(row[5] for row in tolerant),
            "otherComponentDifferences": sum(row[6] for row in tolerant),
        }
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
