   const {p,top,code,kind}=rr,q0=top+38;
   assert(cfg===rr.cfg&&dg===rr.rfSHA256);
   const atoms=[b.readUInt32LE(p+11),b.readUInt32LE(p+15)];
   assert(atoms[0]!==atoms[1]&&atoms.every(v=>v>0&&v<65536));
   const k=b.readUInt32LE(q0+8)+':'+b.readUInt32LE(q0+12);
   const suffix=b.readInt32LE(q0+16),sh=[-4,-2,2,4].map(d=>b.readInt32LE(q0+16+d));
   const evidence={h,i,cfg,code,p,top,classWitness:kind??null,states:scope.length,ownPrimary:0,zeroDoc:b.readUInt16LE(q0+6)===0,
                   present:[0,0],named:[0,0],full:[0,0],wider:[0,0],coexist:[0,0,0],otherOwnerFit:[0,0],
                   shifts:[[0,0,0,0],[0,0,0,0]],hits:[[],[]],sameChain:[],adjacentMain:[],orderedMainReach:[0,0],linkedPairDistance:[]};
   for(const [j,t,M] of scope){
    evidence.ownPrimary+=j===0&&t===null;
    const rs=atoms.map((a,k0)=>{
     const own=M.get(k)??[],P0=[...M.atoms].filter(([,w])=>w.size===1&&w.has(a)),
       named=own.filter(x=>x[2]===a),full=named.filter(x=>x[4].length===1&&x[4][0]===suffix),
       wider=named.filter(x=>x[4].length>1&&x[4][0]===suffix);
     evidence.present[k0]+=P0.length>0;evidence.named[k0]+=named.length>0;
     evidence.full[k0]+=full.length>0;evidence.wider[k0]+=wider.length>0;
     evidence.otherOwnerFit[k0]+=Array.from(M.entries()).some(([key,v])=>key!==k&&v.some(x=>x[2]===a&&x[4].length===1&&x[4][0]===suffix));
     for(const [d,v] of sh.entries())evidence.shifts[k0][d]+=named.some(x=>x[4].length===1&&x[4][0]===v);
     for(const f of full)for(const v of M.atomFacts.get(f[1])??[])evidence.hits[k0].push([j,t,f[0],f[1],f[3],v]);
     return [P0.length>0,named.length>0,full.length>0];
    });
    for(let i=0;i<3;i++)evidence.coexist[i]+=rs[0][i]&&rs[1][i];
   }
   const paths=new Map(scope.filter(([j,t])=>t&&t.fork===0).map(([j,t])=>[j+':'+t.id,t]));
   function chain(j,p,q){
    let len=0;const seen=new Set();
    while(p&&q&&!seen.has(p.id)){
     if(p.id===q.id)return len;
     seen.add(p.id);const n=paths.get(j+':'+p.to);
     if(n?.prev!==p.id)break;
     p=n;len++;
    }
    return null;
   }
   for(const [j,t,f,B,type,attr] of evidence.hits[0])for(const [j2,t2,f2,B2,type2,attr2] of evidence.hits[1]){
    if(j!==j2||f!==f2||B!==B2||type!==type2||!attr.every((x,i)=>attr2[i]===x))continue;
    if((t?.id??null)===(t2?.id??null))continue;
    const pair=[j,t?.id??null,t2?.id??null,f,B,type,attr];
    evidence.sameChain.push(pair);
    const go=chain(j,t,t2),back=chain(j,t2,t);
    evidence.orderedMainReach[0]+=go!==null;
    evidence.orderedMainReach[1]+=back!==null;
    evidence.linkedPairDistance.push([go,back]);
    if(t&&t2&&t.fork===0&&t2.fork===0&&((t.to===t2.id&&t2.prev===t.id)||(t2.to===t.id&&t.prev===t2.id)))
      evidence.adjacentMain.push(pair);
   }
   out.push(evidence);
  }
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.p-b.p)));
