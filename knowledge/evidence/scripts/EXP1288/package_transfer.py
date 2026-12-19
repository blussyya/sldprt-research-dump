"""Combine redacted count, owner and display results as separate witnesses."""
import json
from hashlib import sha256
from pathlib import Path
import sys

root = Path(sys.argv[1])

def load(name):
    return json.loads((root / name).read_bytes())

scope = load("census.json")
heads = load("primary-before-reference.json")
imports = load("withheld-imports-before-display.json")
saved = load("withheld-imports-display.json")
counts = load("independent-primary-step-counts.json")
atoms = load("independent-atom.json")
assert all(not g["localDirectory"] for g in scope["groups"].values())
assert len(heads) == 1255
assert counts["cohorts"]["Net"]["strictSameReferenceSolidCount"] == 827
assert all(q["predicatePasses"] for q in imports) and len(imports) == 3
assert all(q["exactCheckedSet"] for q in saved) and len(saved) == 3
assert sum(len(g["bodySets"]["head"]["bodies"]) for g in heads) >= 1378
print(json.dumps({
    "census": scope,
    "sourceHeadDecisions": heads,
    "sourceHeadFingerprint": sha256((root / "primary-before-reference.json").read_bytes()).hexdigest(),
    "stepCountWitness": counts,
    "archiveAtomWitness": atoms,
    "heldOutImportSourceDecisions": imports,
    "heldOutImportSourceFingerprint": sha256((root / "withheld-imports-before-display.json").read_bytes()).hexdigest(),
    "heldOutImportDisplayWitness": saved,
}, indent=2))
