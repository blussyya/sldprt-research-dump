"""Compare the two runs by file, stream, save code and cache offset."""
from collections import Counter
from pathlib import Path
import json
import sys


def index(data):
    rows={tuple(r[:4]):r[4:] for r in data["byPart"]}
    assert len(rows)==len(data["byPart"])
    return rows


def compare(primary,repeat,control):
    a,b,c=[json.loads(Path(p).read_bytes())for p in (primary,repeat,control)]
    assert a==b
    M,N=index(a),index(c)
    assert M.keys()>=N.keys()
    added=[[*k,*M[k]]for k in sorted(M.keys()-N.keys())]
    changes=[[*k,N[k],M[k]]for k in sorted(N)if M[k]!=N[k]]
    assert all(x[5]>0 for x in added)
    assert all(x[-2][0]==x[-1][0] for x in changes)
    return dict(parts=a["counts"]["parts"],tested=a["counts"]["testedCache"],
                addedCases=len(added),addedParts=len({r[0]for r in added}),
                addedByVersion=Counter(row[2] for row in added),
                addedStatus=Counter(row[4] for row in added),
                oldAlternativesChanged=len(changes),
                nativeMatchesAdded=a["counts"]["matchingNativeFaces"]-c["counts"]["matchingNativeFaces"],
                inappropriateShiftMatches=a["counts"]["shiftedControlMatches"],
                added=added,oldAlternatives=changes)


if __name__=="__main__":
    assert len(sys.argv)==7
    O,H=[compare(*sys.argv[i:i+3]) for i in (1,4)]
    print(json.dumps(dict(original=O,heldout=H),indent=2,sort_keys=True))
