"""Reuse raw topology and dyadic scalar helpers from the cylinder proof."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
prefix=s[:s.index('const bandMap=')]
helpers=s[s.index('function sameSet'):s.index('function certify')]
print(prefix+helpers+Path(sys.argv[2]).read_text())
