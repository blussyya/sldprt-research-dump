"""Select checked native words from previously outside or unknown intervals."""
import json
from pathlib import Path
import sys

ranges = json.loads(Path(sys.argv[1]).read_text())
outside = [r for r in ranges if r[-1] == "outside"]
unknown = [r for r in ranges if "Unknown" in r[-1]]
assert sum(r[4]-r[3] for r in outside)==32
assert sum(r[4]-r[3] for r in unknown)==24
print(json.dumps({"outsideBytes":32,"refinedUnknownBytes":24,"ranges":sorted(outside+unknown)},
                 separators=(",",":"),sort_keys=True))
