"""Use the established exact dyadic and raw index helpers."""
from pathlib import Path
import sys
prior=Path(sys.argv[1]).read_text()
start=prior.index('function check(f,M,N,F,E,V)')
print(prior[:start])
print(Path(sys.argv[2]).read_text())
