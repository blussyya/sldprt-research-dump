"""Use the checked half-turn for its three known feature placements."""
import json
from pathlib import Path
import sys

source,half=map(Path,sys.argv[1:])
src=json.loads(source.read_text())
fixed=json.loads(half.read_text())
known={485,493,1735}
addresses={(r['file'],r['stream'],r['at']):r for r in fixed['rows']if r['owner']in known}
assert len(addresses)==291
for i,r in enumerate(src['rows']):
    if r['owner'] in known:
        a=r['file'],r['stream'],r['at']
        assert r['file'].startswith('4803f393') and r['stream']==9
        src['rows'][i]=addresses.pop(a)
assert not addresses
print(json.dumps(src))
