"""Read configuration identities with the EXP-191 headers; emit no names."""
import base64
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "EXP191"))
from manager import headers, manager

fixtures = json.load(sys.stdin)
out = {}
for sha, row in fixtures.items():
    src = {k: base64.b64decode(row[k]) if row[k] else None for k in ("cmgr", "header")}
    cmgr, header = None, None
    try:
        if src["cmgr"]:
            cmgr = manager(src["cmgr"])
    except (AssertionError, UnicodeError, IndexError, ValueError, TypeError):
        pass
    except Exception:
        pass
    try:
        if src["header"]:
            header, _ = headers(src["header"], row["code"])
    except (AssertionError, UnicodeError, IndexError, ValueError, TypeError):
        pass
    except Exception:
        pass
    out[sha] = {
        "header": [{"flag": q[3], "id": q[4], "stamp": q[5]} for q in header] if header else None,
        "managerIds": [q[3] for q in cmgr] if cmgr else None,
        "headerAndManagerNamesAgree": (
            {(q[4], q[6]) for q in header} == {(q[3], q[4]) for q in cmgr}
            if header and cmgr else None
        ),
    }
json.dump(out, sys.stdout)
