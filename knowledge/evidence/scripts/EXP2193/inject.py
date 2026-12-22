from pathlib import Path
import sys
s,d=map(Path,sys.argv[1:])
a=(s/'EXP1589/read.cjs').read_text().split('const records=[];',1)[0]
p=s/'EXP1945/inspect.inc';b=p.read_text();
b=b.replace('   for(const f of [o,u]){','''   if(q.targets.includes(a.index)){
       assert(a.values.curve===0);
       audit.push({h,cfg:q.sel.selected,code:q.code,edge:a.index,edgeWord:a.values.tolerance,
                  sides:[o,u].map(f=>tangentSide(f,N))});
   }
   for(const f of [o,u]){''')
b=b.replace('if(!zeroOnly)assert(expectedFiles===1214);','assert(expectedFiles===3&&audit.length===53);')
b=b[:b.rfind('console.log(')]+"console.log(JSON.stringify(audit.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge)));\n}\n"
print(a+(d/'extract.inc').read_text()+b,end='')
