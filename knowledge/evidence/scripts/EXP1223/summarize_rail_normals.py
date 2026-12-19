"""Keep aggregate scores and per-strip checks for the closest normal forms."""
from pathlib import Path
import json
import sys


def main(source):
    result=json.loads(source.read_bytes())
    c=result["counts"]
    n=c["comparedNormalComponents"]
    scores=[]
    for k,v in c.items():
        if not k.endswith(" complete"):
            continue
        k=k.removesuffix(" complete")
        scores.append(dict(form=k,complete=v,exactComponents=n-c[k+" wrongNonzero"]-c[k+" mismatchedZeroSign"]))
    direct,=[x for x in scores if x["form"]=="direct"]
    candidates=[x for x in scores if x["form"]!="direct"]
    bestFull=max(candidates,key=lambda x:(x["complete"],x["exactComponents"]))
    bestComponents=max(candidates,key=lambda x:(x["exactComponents"],x["complete"]))
    keep={q["form"] for q in (direct,bestFull,bestComponents)}
    rows=[]
    for r in result["rows"]:
        keys=("h","face","displayIndex","writer","n","expected")
        row={k:r[k] for k in keys}
        row["selected"]={k:r["variants"][k] for k in sorted(keep)}
        rows.append(row)
    print(json.dumps(dict(strips=c["compared"],components=n,direct=direct,bestFull=bestFull,
                          bestComponents=bestComponents,scores=scores,rows=rows),
                     sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main(Path(sys.argv[1]))
