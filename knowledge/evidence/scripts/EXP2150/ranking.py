from pathlib import Path
import sys
s=Path(sys.argv[1]).resolve()
p=s/'EXP2112/rank.py'
source=p.read_text()
cut='summary=dict(through=2093,byRole={'
append='2093)\ndef new_delta'
assert source.count(cut)==source.count(append)==1
source=source.replace(append,'2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144)\ndef new_delta')
source=source.replace("'Config-N-ResolvedFeatures':3694564,'Config-N':813584","'Config-N-ResolvedFeatures':3693972,'Config-N':801621")
exec(compile(source[:source.index(cut)]+"print(json.dumps(dict(rows=raw,grouped=out),separators=(',',':')))\n",str(p),'exec'))
