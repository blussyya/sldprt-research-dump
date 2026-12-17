"""EXP-502. Use the published atlas through EXP-502 for offset lookups."""
import sys
from pathlib import Path

from coverage import ATLAS_DELTAS

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP380'))
import lookup_atlas

if __name__=='__main__':
    lookup_atlas.ATLAS_DELTAS=ATLAS_DELTAS
    lookup_atlas.main(sys.argv[1:])
