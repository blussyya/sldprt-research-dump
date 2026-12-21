from pathlib import Path
import sys
p=Path(__file__).parent
base=sys.stdin.read()
old='  reports.push({h:item.sha256,'
assert base.count(old)==1
base=base.replace("  const raw=fs.readFileSync(path.join(FIX,item.sha256+'.sldprt'));", "  if(!['69a1787c','e0bebc7d','e4096411'].includes(item.sha256.slice(0,8)))continue;\n  const raw=fs.readFileSync(path.join(FIX,item.sha256+'.sldprt'));")
base=base.replace(old,old+"precision:measure(xt,g,N,body),")
marker='const reports=[];'
assert base.count(marker)==1
print(base.replace(marker,(p/'precision.inc').read_text()+'\n'+marker),end='')
