   const {a,z,p,code}=rr;
   assert(rr.digest===dg&&rr.cfg===cfg&&z-p===303);
   const k=(x)=>b.readUInt32LE(x+8)+':'+b.readUInt32LE(x+12);
   const sh=(x)=>x>=0&&x<32768+32767&&x>=32768;
   const rh=(p)=>p>=0&&p+16<=b.length&&sh(b.readUInt16LE(p))&&b.readUInt16LE(p+2)===0&&sh(b.readUInt16LE(p+4))&&b.readUInt16LE(p+6)<32767&&b.readUInt32LE(p+8)>0&&b.readUInt32LE(p+8)<65536&&b.readUInt32LE(p+12)>=700000000&&b.readUInt32LE(p+12)<=2200000000;
   assert(rh(a-16)&&b.subarray(p,p+19).equals(b.subarray(p+112,p+131)));
   const atom=[b.readUInt32LE(p+11),b.readUInt32LE(p+15)],target=[k(a-16),b.readInt32LE(a)];
   const sentinel=Buffer.alloc(16);sentinel.writeDoubleLE(1e100,0);sentinel.writeDoubleLE(1e100,8);
   const direct=[];
   function component(x){
    const q=x+50;
    if(x<0||q+58>b.length||!sh(b.readUInt16LE(x))||!sh(b.readUInt16LE(x+2))||b.readUInt16LE(x+4)!==2||
       b[q-3]!==0||!sh(b.readUInt16LE(q-2))||!b.subarray(q+20,q+36).equals(sentinel)||b.readUInt16LE(q+36)!==0)return null;
    const f=b.readUInt32LE(q),g=b.readUInt32LE(q+4),r=b.readUInt32LE(q+8);
    if(!((f===1&&g===0)||(f===0xffffffff&&g===0xffffffff))||r<1||r>38||!rh(q+38))return null;
    return [k(q+38),b.readInt32LE(q+54)];
   }
   for(let x=b.indexOf(sentinel);x!==-1;x=b.indexOf(sentinel,x+1)){
    const q=x-70,v=component(q);
    if(!v||q<0||!b.subarray(q,q+19).equals(b.subarray(p,p+19)))continue;
    const shifts=[-4,-2,2,4].map(d=>Boolean(component(q+d)));
    direct.push({p:q,first:[q+11,q+15],second:[q+15,q+19],sameTargetName:v[0]===target[0],
                 sameFirstSuffix:v[1]===target[1],shifts,test:v});
   }
   function evaluate(states,query,withPhases=false){
    const [name,suffix]=query;
    const out={states:states.length,atomInState:[0,0],stampWithAtom:[0,0],fullOneWord:[0,0],widerPrefix:[0,0],
               firstStamp:[0,0],phases:[]};
    for(const [j,t,M] of states){
     const N=M.get(name)??[];
     const rows=atom.map(n=>{
      if(!n)return {present:0,stamp:[],full:[],wider:[]};
      const assigned=[...M.atoms].filter(([,v])=>v.size===1&&v.has(n));
      const present=assigned.length>0;
      const stamp=N.filter(x=>x[2]===n),full=stamp.filter(r=>r[4].length===1&&r[4][0]===suffix),
            wider=stamp.filter(r=>r[4].length>1&&r[4][0]===suffix);
      return {present:Number(present),stamp,full,wider,atomFacts:assigned.map(([i])=>[i,M.atomFacts.get(i)])};
     });
     for(const [i,r] of rows.entries()){
      out.atomInState[i]+=r.present;
      out.stampWithAtom[i]+=r.stamp.length>0;
      out.fullOneWord[i]+=r.full.length>0;
      out.widerPrefix[i]+=r.wider.length>0;
      out.firstStamp[i]+=j===0&&t===null&&r.stamp.length>0;
     }
     if(withPhases&&rows.some(r=>r.present))out.phases.push([j,t,rows.map(r=>[
       r.present,r.stamp.length,r.full.map(a=>[a[0],a[1],a[3]]),r.wider.length,r.atomFacts??[]])]);
    }
    return out;
   }
   const held=rr.h.startsWith('0739c559');
   const outScope={h,i,cfg,code,a,z,p,adjacentZero:atom[1]===0,target:evaluate(scope,target,held),
      sibling:siblings.map(x=>[Number(/Config-([0-9]+)-Partition/i.exec(x.name)[1]),evaluate(parsed(x),target,false)])};
   outScope.live=direct.map(({test,...info})=>({...info,native:evaluate(scope,test,held)}));
   out.push(outScope);
  }
 }
}
assert.equal(W.size,0);
assert.equal(out.length,7);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
