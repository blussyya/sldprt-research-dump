"""EXP-913. Verify empty box arrays by the same class tag as their populated copies."""
from pathlib import Path
from collections import Counter, defaultdict
import json
import struct
import sys

P=Path(__file__).resolve().parents[1]
for n in (183,192,195,909,911):
    sys.path.insert(0,str(P/f'EXP{n}'))
from parameters import inputs
from read_flat_body_links import read as read_links
from read_owned_flat_rectangles import read as read_boxes

AFTER_NODE={7000:195,12000:189,14000:195,16000:189,18000:189}


def read(root,maps):
    owned=defaultdict(list)
    for r in read_links(root,maps):
        owned[r['file']].append(r)
    more={(x['file'],x['stream']):x for x in read_boxes(root,maps)}
    results=[]
    for f in inputs(root,maps):
        for r in owned.pop(f['sha'],[]):
            key=f['sha'],r['stream']
            b=f['streams'][r['stream']]['data']
            live={x['boxAt']:x['rectangleAt']for x in r['rows'] if x['rectangleAt'] is not None}
            if key in more:
                live.update({x['source']:x['body']for x in more[key]['resolved']})
            tag,={struct.unpack_from('<H',b,a)[0]for a in live.values()}
            empty=[]
            for y in r['rows']:
                p=y['boxAt']+AFTER_NODE[r['save']]
                if y['boxAt'] in live:
                    addr=live[y['boxAt']]
                    assert addr==p and struct.unpack_from('<HH',b,addr)==(tag,4)
                    continue
                hits=[]
                for d in (-2,0,2,4):
                    a=p+d
                    read_tag,*rest=struct.unpack_from('<6H',b,a)
                    if read_tag==tag and rest==[0]*5:
                        hits.append((d,a))
                (d,a),=hits
                assert d in (0,2)
                empty.append(dict(atom=y['atom'],modifier=y['modifier'],sketch=y['boxAt'],
                                  header=a,displacementBytes=d,pointCountAt=a+2,lineCountAt=a+6))
            results.append(dict(file=f['sha'],stream=r['stream'],save=r['save'],tag=tag,
                                checkedNonempty=len(live),empty=empty))
    assert not owned
    return sorted(results,key=lambda r:(r['file'],r['stream']))


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:])),indent=2))
