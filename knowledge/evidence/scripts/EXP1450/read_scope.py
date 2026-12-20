"""Pass only the published Config-N and legacy body spans to the checker."""
import gzip
import json
import lzma
from pathlib import Path
import sys

scripts=Path(sys.argv[1])
atlas=json.loads(lzma.decompress((scripts/'EXP186/atlas.json.xz').read_bytes()))
file='77b81e1ca94b266e4c977bb3ec8fbb9cac294f394ff9d5a2b2b208fb401e0f1a'
code,container,size,spans,streams=atlas[file]
assert code==1950 and container=='ole'
selected={10:'Config-0',11:'Config-0-Body'}
assert {i:streams[i][0]for i in selected}=={10:'Config-N',11:'Config-N-Body'}
with gzip.open(scripts/'EXP173/ranges.json.gz')as f:
    [[_,_,_,planes]]=[r for r in json.load(f)if r[:2]==[file[:8],10]]
print(json.dumps(dict(file=file,code=code,size=size,planes=planes,
     spans=[r for r in spans if len(r)>3 and r[2]in ('stream','miniStream')and r[3]in selected],
     streams=[[i,name,streams[i][1]]for i,name in selected.items()]),separators=(',',':')))
