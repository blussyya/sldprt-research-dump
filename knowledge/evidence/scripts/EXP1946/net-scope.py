from pathlib import Path
import json,lzma,sys
s,p=map(Path,sys.argv[1:])
with lzma.open(s/'EXP1448/checked.json.xz','rt') as f:
    rows=sorted((q['h'],q['code'],-1,0,0) for q in json.load(f)['rows'] if q['group']=='net' and q['code'] in (7000,8000) and (p/(q['h']+'.sldprt')).is_file())
assert rows
print(json.dumps(dict(rows=rows),separators=(',',':')))
