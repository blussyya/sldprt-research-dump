from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
s=s.replace(" const r=residual.get(key(proof.h,t.stream,t.frame));assert(r);",''' const net=t===null;
 const r=net?g.spans.filter(s=>s.label==='FIN.next_at_vx').map(s=>[s.start,s.end,s.label,s.kind]):
     residual.get(key(proof.h,t.stream,t.frame));
 assert(r);''')
a=s.index(" function vchain(v){")
b=s.index(" const accepted=[],refused=[];",a)
s=s[:a]+''' function vchain(v,body){
   if(vs.has(v.index))return vs.get(v.index);
   const all=new Set(byVertex.get(v.index)),seen=new Set(),head=p(v,'fin');
   let n=head;
   while(n&&all.has(n)&&!seen.has(n)){
     const f=N.get(n),e=to(f,'edge');
     if(f?.type!==17||p(f,'vertex')!==v.index||e?.type!==16||p(e,'owner')!==body)break;
     seen.add(n);n=p(f,'next_at_vx');
   }
   const result={count:seen.size,actual:all.size,stop:n===0?'literalNull':n===head?'headCycle':n===null?'omitted':'foreignOrUnproved'};
   result.complete=!!head&&seen.size===all.size&&n===0;
   vs.set(v.index,result);return result;
 }
'''+s[b:]
a=s.index("       const sameV=ownedV&&vchain(v);")
b=s.index("     }else why='completeOwnOrPeerLoopUnproved';",a)
s=s[:a]+'''       const chain=ownedV?vchain(v,owned.index):null;
       const dummyFields=['loop','backward','forward','curve','next_at_vx'].every(k=>p(f,k)===0);
       const pairedVertexNull=p(f,'vertex')===0&&p(q,'vertex')===0;
       scope=[f.index,q.index,e.index,owned.index,linked?'attached':'unloopedPeer',L?.f??null,M?.f??null,
              ownedV?v.index:null,chain,dummyFields];
       why='roleNotIndependentlyBound';
       if(k==='next_at_vx'){
         const n=N.get(x);
         if(x===0&&pairedVertexNull&&z-a===2&&xt.readInt16BE(a)===1){
            role=linked?'attachedPairedNullVertexNoSuccessor':'unloopedPairedNullVertexNoSuccessor';
         }else if(ownedV&&chain.complete){
            if(x===0)role='literalNullCompleteVertexChainTail';
            else if(n?.type===17&&p(n,'vertex')===v.index)role='sameOwnedVertexCompleteChainSuccessor';
         }else if(open&&dummyFields&&x===0&&z-a===2&&xt.readInt16BE(a)===1){
            role='unloopedFiveNullForm';
         }else if(ownedV)why='vertexChain:'+chain.stop;
         else why='noProvedVertexOrPairedNull';
       }
'''+s[b:]
s=s.replace("if(s.kind!=='p'){refused.push([a,z,field,'notPointer']);continue;}","if(s.kind!=='p'||field!=='FIN.next_at_vx'){refused.push([a,z,field,'notProposed']);continue;}")
s=s.replace(" const r=net?g.spans.filter"," const r=net?g.spans.filter")
print(s,end='')
