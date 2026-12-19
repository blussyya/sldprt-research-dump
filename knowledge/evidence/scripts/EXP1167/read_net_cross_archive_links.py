"""Keep naming-row witnesses in files with a later feature class declaration."""
from collections import Counter
from pathlib import Path
import struct,sys

p=Path(__file__).resolve().parents[1]/'EXP362'
sys.path.insert(0,str(p))
import cross_archive_naming as reader
original = reader.indexed_seconds
counts=Counter()

def indexed(*args):
    try:
        return original(*args)
    except (AssertionError,IndexError,ValueError,struct.error):
        counts['unsupportedIndexedNodePrefix']+=1
        return {}

reader.indexed_seconds=indexed
reader.main(*map(Path,sys.argv[1:]))
print(dict(counts),file=sys.stderr)
