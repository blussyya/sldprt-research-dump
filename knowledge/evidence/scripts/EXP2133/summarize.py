from pathlib import Path
import json,sys
rows=json.loads(Path(sys.argv[1]).read_bytes())
out=[]
for r in rows:
    m=r['native']
    out.append(dict(h=r['h'],i=r['i'],c=r['c'],cfg=r['cfg'],at=r['at'],body=r['body'],z=r['z'],
                    name=r['name'],width=r['width'],states=m['states'],stampStates=m['stamps'],
                    matches=m['main'],shifted=m['shifts'],
                    siblings=[[cfg,m['states'],m['stamps'],len(m['main']),m['shifts']]
                              for cfg,m in r['siblings']]))
print(json.dumps(out,separators=(',',':'),sort_keys=True))
