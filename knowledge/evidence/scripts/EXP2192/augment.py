from pathlib import Path
import sys

s=Path(sys.argv[1])
source=sys.stdin.read()
a=" if(host.name!=='PLANE')return rec;"
b=""" if(host.name==='B_SURFACE'){
   const located=n=>{
     const p=rawNode.get(n);assert(p);
     const fields=new Map();
     for(const [key,slot]of p.words)if(slot.node===p.node.index)fields.set(slot.label,slot);
     return {n:p.node,spans:new Map([[p.node.index,fields]]),b:p.bytes,le:p.le};
   };
   const ptr=(n,k)=>{rawPointer(n,k);return {i:n.values[k]};};
%s
   rec.peerInput=inputsToEvaluate(t,sp,{p:A},{p:B});assert(rec.peerInput);
   return rec;
 }
 if(host.name!=='PLANE')return rec;"""%(s/'EXP1790/extract.inc').read_text()
assert source.count(a)==1
print(source.replace(a,b),end='')
