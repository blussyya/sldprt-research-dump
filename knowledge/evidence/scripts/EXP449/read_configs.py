"""Read the saved configuration flags on the ambiguous native-only cases."""
import gzip,json,re,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP191'))
from manager import inputs,headers,manager,features,PARTITION

root,maps,rows=map(Path,sys.argv[1:4])
wanted={r[1]:r[0] for r in json.loads(gzip.decompress(rows.read_bytes())) if r[4]=='primary'}
out=[]
for f in inputs(root,maps):
    h,c=f['sha'],f['version']
    if h not in wanted:
        continue
    types={s['type']:s for s in f['streams']}
    ids=sorted(int(m[1]) for s in f['streams'] if (m:=PARTITION.fullmatch(s['name'])))
    H,M=types['CMgrHdr2'],types['CMgr']
    X=types.get('Features__ZLB') or types['Features']
    active=[(r[4],r[6]) for r in headers(H['data'],c)[0] if r[3]==1]
    cfg=manager(M['data'])
    xml=features(X)[0]
    xml_active=sorted(k for k,v in xml.items() if v.get('swMostRecentConfiguration')=='YES')
    out.append(dict(id=wanted.pop(h),sha=h,code=c,active=[r[0] for r in active],
                    agrees=len(active)==1 and (cfg[0][3],cfg[0][4])==active[0],
                    xmlAgrees=xml_active==[r[0] for r in active],partitionIDs=ids))
assert not wanted
for r in sorted(out,key=lambda q:q['id']):
    print(json.dumps(r,sort_keys=True,separators=(',',':')))
