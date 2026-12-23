from pathlib import Path
import sys
s,d=map(Path,sys.argv[1:])
p=s/'EXP2231/read.cjs'
a=p.read_text()
lo=a.index('const kept=rows.filter')
hi=a.index('const W=',lo)
a=a[:lo]+'''const pinned=new Map(JSON.parse(fs.readFileSync(process.env.WITNESS)).map(r=>[r.h,r]));
const kept=rows.filter(q=>pinned.has(q.h));
assert.equal(kept.length,pinned.size);
'''+a[hi:]
start=a.index(' function own(n){')
end=a.index('\n}\nassert.equal(W.size,0);',start)
print(a[:start]+(d/'inspect.inc').read_text()+a[end:])
