"""Add the checked follow-up intervals without changing the first expanded packet."""
import json
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"EXP1283"))
from propose_expanded_visual import clip, load


def main(prior,proof,out):
    selected={(d,i,j):[[a,z,'outside'] for a,z in rs]
              for d,i,j,rs in load(prior)['remaining']}
    rows={(d,i,j):rr for d,i,j,rr in load(proof)['rows']}
    labels,change,remaining=Counter(),[],[]
    for key,atlas in sorted(selected.items()):
        new,left=[],[]
        for a,z,label in clip(rows.get(key,()),atlas):
            if label is None:
                left.append([a,z])
            else:
                new.append([a,z,label])
                labels[label]+=z-a
        if new:
            change.append([*key,new])
        if left:
            remaining.append([*key,left])
    added=sum(labels.values())
    unknown=sum(v for k,v in labels.items() if k.endswith('Unknown'))
    rest=sum(z-a for *_,rr in remaining for a,z in rr)
    assert added+rest==sum(z-a for rr in selected.values() for a,z,_ in rr)
    o=dict(added=added,unknown=unknown,left=rest,byLabel=labels,
           proposals=change,remaining=remaining)
    out.write_text(json.dumps(o,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(o,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
