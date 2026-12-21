"""Match all candidate manager ranges and digests to the independent record proof."""
import json
from pathlib import Path
import sys

evidence = Path(sys.argv[1])
mode = sys.argv[2]
proof = json.load(open(sys.argv[3]))
assert proof['mode'] == mode
olders = json.load(open(evidence/'EXP2021'/f'older-{mode}.json'))['rows']
current = (evidence/'EXP2021/width231-original.json' if mode == 'original'
           else evidence/'EXP2014/net.json')
ordinary = json.load(open(current))['rows']
previous = {(r[0],r[1]):(r[5],r[2],r[3],r[-1]) for r in olders}
for r in ordinary:
    key = r[0],r[1]
    assert key not in previous
    previous[key] = (231,r[2],r[3],r[-2])
actual = {(h,i):(size,code,start,digest) for h,i,size,code,start,digest,_ in proof['rows']}
assert actual == previous
assert len(actual) == len(proof['rows']) == len(olders)+len(ordinary)
