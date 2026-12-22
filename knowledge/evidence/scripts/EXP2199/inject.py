from pathlib import Path
import sys
s=Path(sys.argv[1]);a=(s/'EXP1589/read.cjs').read_text().split('const records=[];',1)[0]
b=(s/'EXP1945/inspect.inc').read_text()
b=b.replace('const records=[];','const records=[],captures=[];')
p="     const role=pt.index+':'+carrier.index;";assert b.count(p)==1
b=b.replace(p,"""     if(q.monitoredPoint.includes(pt.index)){
       assert(pt.values.owner===vertex.index);
       const bits=values=>values.map(v=>{const out=Buffer.alloc(8);out.writeDoubleBE(v);return out.toString('hex');});
       captures.push({h,code:q.code,config:q.sel.selected,edge:a.index,fin:f.index,face:face.index,
                      point:pt.index,plane:carrier.index,P:bits(P),O:bits(O),N:bits(A)});
     }
"""+p)
b=b.replace('if(!zeroOnly)assert(expectedFiles===1214);','assert(expectedFiles===3);')
b=b[:b.rfind('console.log(')]+"console.log(JSON.stringify(captures));\n}\n"
print(a+b,end='')
