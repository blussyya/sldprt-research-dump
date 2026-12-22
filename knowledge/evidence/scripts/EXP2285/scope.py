import json
import lzma
import sys
from pathlib import Path
want={x['h'] for x in json.loads(Path(sys.argv[2]).read_bytes())}
src=[x for x in json.load(lzma.open(sys.argv[1]))['rows'] if x['h'] in want]
assert len(src)==len(want)==6 and all(x['group']=='original' and x['sel']['selected'] is not None for x in src)
print(json.dumps({'rows':src}))
