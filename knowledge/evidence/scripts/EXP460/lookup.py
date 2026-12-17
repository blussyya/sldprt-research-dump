"""EXP-460. Use the published atlas through EXP-459 for offset lookups."""
import sys
from pathlib import Path

from count_coverage import ATLAS_DELTAS

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP380'))
import lookup_atlas

if __name__=='__main__':
    lookup_atlas.ATLAS_DELTAS=ATLAS_DELTAS
    lookup_atlas.main(sys.argv[1:])
