"""EXP-569. Read EXP-280 prefixes after either first face class."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'EXP280'))
import downstream_reference_lists as lists

if __name__=='__main__':
    lists.FIRST = (lists.FIRST,lists.decl('moEndFaceSurfIdRep_c'))
    lists.main(*map(Path,sys.argv[1:]))
