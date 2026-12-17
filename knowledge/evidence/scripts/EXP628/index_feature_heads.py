"""EXP-628. Save feature-node offsets checked against the keyword index."""
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP203'))
from feature_nodes import xml,candidates,features_tag,inputs

BAD = (AssertionError,IndexError,KeyError,UnicodeError,ValueError)


if __name__=='__main__':
    root,maps,out = map(Path,sys.argv[1:])
    rows = []
    for f in inputs(root,maps):
        key = next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        if key is None:
            continue
        known = {(int(v.get('id')),v.get('Name')) for v in xml(key) if v.get('id') and v.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b = s['data']
            try:
                matches = [(p,i) for p,_,i,n in candidates(b,features_tag(b)) if (i,n) in known]
            except BAD:
                continue
            if matches:
                rows.append([f['sha'],s['id'],matches])
    rows.sort(key=lambda r:r[:2])
    out.write_text(json.dumps(rows,separators=(',',':'))+'\n')
