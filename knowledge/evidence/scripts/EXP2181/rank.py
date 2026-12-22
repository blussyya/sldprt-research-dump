from pathlib import Path
import sys

s = Path(sys.argv[1]).resolve()
p = s/'EXP2150/ranking.py'
a = p.read_text()
x = '2143,2144)'
y = "3693972,'Config-N':801621"
assert a.count(x) == a.count(y) == 1
a = a.replace(x, '2143,2144,2149,2150,2165)').replace(y, "3693872,'Config-N':783819")
exec(compile(a, str(p), 'exec'))
