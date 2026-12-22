from pathlib import Path
import sys
s,d=map(Path,sys.argv[1:])
p=s/'EXP1945/inspect.inc'
a=(s/'EXP1589/read.cjs').read_text().split('const records=[];',1)[0]
b=p.read_text()
b=b.replace('   for(const f of [o,u]){','''   if(h.startsWith('5f8e9db3')&&[86,155].includes(a.index)){
       assert(rawPointer(a,'curve')===0);
       output.push({edge:a.index,hash:h,frame:rawNode.get(a).frame,edgeWord:precision(a),
           sides:[[o,u],[u,o]].map(([f,g])=>trimEvidence(a,f,g,N))});
   }
   for(const f of [o,u]){''')
b=b[:b.rfind("console.log(")]+"console.log(JSON.stringify(output));\n}\n"
b=b.replace('if(!zeroOnly)assert(expectedFiles===1214);','')
early=(d/'raw.inc').read_text()
print(a+early+b)
