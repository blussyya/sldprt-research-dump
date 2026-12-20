"""Audit the atlas with the ten ordinary native frame refinements."""
import importlib.util
from pathlib import Path

base = Path(__file__).absolute().parent.parent
spec = importlib.util.spec_from_file_location('previous', base/'EXP1669'/'coverage.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)

checked, merge, read = previous.checked, previous.merge, previous.read
ATLAS_DELTAS = (*previous.ATLAS_DELTAS, 1671)

def main():
    previous.merge = merge
    previous.ATLAS_DELTAS = ATLAS_DELTAS
    previous.main()

if __name__ == '__main__':
    main()
