from pathlib import Path
import sys
p=Path(sys.argv[1]);d=Path(__file__).parent
s=(p/'EXP2231/read.cjs').read_text()
s=s[:s.index('const kept=')]+'''const kept=rows;
const pinned=new Map(JSON.parse(fs.readFileSync(process.env.WITNESS)).map(r=>[r.h,r]));
'''+s[s.index('const W='):]
print(s[:s.index(' const count={}')] + (d/'audit.inc').read_text() + '\n' +s[s.index('}\nassert.equal(W.size'):])
