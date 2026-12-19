"""Read configuration flags and compare the separate document property."""
import base64
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "EXP191"))
from manager import headers, manager

out = {}
for sha, row in json.load(sys.stdin).items():
    raw = {k: base64.b64decode(v) if v else None for k, v in row.items() if k != "code"}
    cmgr = None
    head = None
    labels = set()
    try:
        if raw.get("cmgr"):
            cmgr = manager(raw["cmgr"])
    except Exception:
        pass
    try:
        if raw.get("head"):
            head, _ = headers(raw["head"], row["code"])
    except Exception:
        pass
    try:
        if raw.get("document"):
            root = ElementTree.fromstring(raw["document"])
            for el in root.iter():
                if el.tag.split("}")[-1] == "property" and el.get("name") == "SW-Configuration Name":
                    labels.add("".join(el.itertext()).strip())
    except (ElementTree.ParseError, ValueError):
        pass
    matches = None
    if len(labels) == 1:
        value = next(iter(labels))
        from_head = {q[4] for q in (head or ()) if q[6] == value}
        from_cmgr = {q[3] for q in (cmgr or ()) if q[4] == value}
        matches = {"header": sorted(from_head), "manager": sorted(from_cmgr)}
    out[sha] = {
        "header": [{"flag": q[3], "id": q[4], "stamp": q[5]} for q in head] if head else None,
        "managerIds": [q[3] for q in cmgr] if cmgr else None,
        "headerAndManagerNamesAgree": (
            {(q[4], q[6]) for q in head} == {(q[3], q[4]) for q in cmgr} if head and cmgr else None
        ),
        "xmlPropertyCount": len(labels),
        "xmlNameToId": matches,
    }
print(json.dumps(out))
