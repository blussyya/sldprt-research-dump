"""Read FIN roles without assigning earlier reciprocal pointers a second time."""
import json
import lzma
from collections import defaultdict
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a="const checked=[...spans.values()].sort((a,b)=>a[0]-b[0]),edits=[],excluded={};"
assert a in s
p=json.load(lzma.open(sys.argv[3]))
rows=defaultdict(list)
for f in p['frames']:
    for x in f['rows']:
        if x['status']=='exact finite LINE cut':
            rows[f['expandedDigest']].append([x['edge'],f['h'],f['stream'],f['frame'],x['body'],x['finOrder'],
                                             [y['v'] for y in x['actualEndpointWords']]])
assert sum(map(len,rows.values()))==36
s=s.replace("function inspect(bytes,g,r){","const finiteLine="+json.dumps(rows,separators=(',',':'))+";\nfunction inspect(bytes,g,r){")
s=s.replace(a,Path(sys.argv[2]).read_text()+a)
s=s.replace("assignmentDigest,notes,excluded,refused};","assignmentDigest,notes,excluded,refused,finRoles,finReject,countsFin,controlsFin,checkedLine};")
sys.stdout.write(s)
