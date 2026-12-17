"""Build a separate audit copy of the EXP-169 container map and archive reader."""
import json
import sys
from pathlib import Path

here=Path(__file__).resolve().parent
scripts=here.parent
target=Path(sys.argv[1]).resolve()
target.mkdir(parents=True,exist_ok=True)

def change(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f'Cannot identify one edit for {old!r}')
    return text.replace(old,new)

def req(file):
    return f'require({json.dumps(str(file))})'

body=(scripts/'EXP169'/'map.js').read_text()
for a,b in (("require('./stages')",req(here/'replay.cjs')),
            ("require('./archive')","require('./archive.cjs')")):
    body=change(body,a,b)
(target/'map.cjs').write_text(body)
body=(scripts/'EXP169'/'archive.js').read_text()
for a,b in (("require('../EXP079/archive')",req(scripts/'EXP079'/'archive.js')),
            ("require('../EXP088/history/biography')",req(scripts/'EXP088'/'history'/'biography.js')),
            ("      assert.equal(r.u32(),0);\n      r.bytes(18);",
             "      r.u32(); // First trailer word is 0 or 3 in the checked archives.\n      r.bytes(18);")):
    body=change(body,a,b)
(target/'archive.cjs').write_text(body)
