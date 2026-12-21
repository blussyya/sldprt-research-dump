from pathlib import Path
import sys
s=Path(sys.argv[1])
q=(s/"EXP1941/native.cjs").read_text()
a=q.index(" const siblings=phys.filter(")
b=q.index("\n }\n}",a)
replacement=""" const scope=parsed(own);
 for(const rr of q.filter(x=>x.i===i)){
   const {a,z,code,source,rawHash,prefixHash,stamp,owner,value}=rr;
   assert(a+4<=z&&dg===rr.rfSHA256&&b.readInt32LE(a)===value);
   assert(hash(b.subarray(a,a+4))===rawHash&&hash(b.subarray(a-16,a))===prefixHash);
   assert(b.subarray(source-16,source+4).equals(b.subarray(a-16,a+4)));
   const word=(v)=>v[0]==='face'&&v[1]===74&&v[3].length===1;
   const facts=[],shifts=[0,0,0,0];let wrong=0;
   for(const [j,t,map]of scope){
     const A=(map.get(owner+':'+stamp)??[]).filter(word);
     const hit=A.filter(v=>v[3][0]===value).map(v=>[v[2],v[4]]);
     if(hit.length)facts.push([j,t,hit]);
     const checks=[-4,-2,2,4];
     for(let k=0;k<checks.length;k++)if(a+checks[k]+4<=z)shifts[k]+=A.filter(v=>v[3][0]===b.readInt32LE(a+checks[k])).length;
     for(const [name,v]of map)if(name!==owner+':'+stamp)wrong+=v.filter(x=>word(x)&&x[3][0]===value).length;
   }
   out.push({h,i,code,a,z,cfg,source,rawHash,prefixHash,
      localStates:scope.length,ownFacts:facts,shiftHits:shifts,wrongOwnerOccurrences:wrong});
 }"""
print(q[:a]+replacement+q[b:])
