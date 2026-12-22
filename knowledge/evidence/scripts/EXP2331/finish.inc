   const stamp=(p)=>b.subarray(p+2,p+4).equals(Buffer.alloc(2))&&b.readUInt16LE(p)>=32768&&b.readUInt16LE(p)<65535&&b.readUInt16LE(p+4)>=32768&&b.readUInt16LE(p+4)<65535&&b.readUInt16LE(p+6)<32767&&b.readUInt32LE(p+8)>0&&b.readUInt32LE(p+8)<65536&&b.readUInt32LE(p+12)>=700000000&&b.readUInt32LE(p+12)<=2200000000;
   assert(stamp(a-16)&&b.readUInt16LE(a+16)===1&&b.readUInt32LE(a+20)===1&&b.readUInt32LE(a+56)===1);
   const left=b.readUInt32LE(a-8)+':'+b.readUInt32LE(a-4),suffix=b.readInt32LE(a);
   const right=z+56<=b.length&&stamp(z+40)?b.readUInt32LE(z+48)+':'+b.readUInt32LE(z+52):null;
   const vals=(p)=>[0,8,16,24].map(k=>W64(b.readDoubleLE(p+k)));
   const x=a+24, v=vals(x);
   const tested=[v,[v[2],v[1],v[0],v[3]],...[-4,-2,2,4].map(d=>vals(x+d))];
   function test(states){
    const r={states:states.length,firstState:0,rollbackStates:0,rightFaceStates:0,rightEdgeStates:0,leftStamps:0,slottedLeftFaceStates:0,slottedLeftEdgeStates:0,leftFaceSuffixWidths:[],leftFullSuffix:0,status:{},ownGuards:0,sameStampOtherSuffixGuards:0,
             rightOtherKeyGuards:0,wrongKeyGuards:0,centre:0,diagonal:0,exact:[0,0,0,0,0,0],
             others:[0,0,0].map(()=>[0,0,0,0,0,0]),evidence:[]};
    for(const [j,t,M] of states){
     r.firstState+=j===0&&t===null;r.rollbackStates+=t!==null;
     r.rightFaceStates+=!!right&&M.widths.has(right);r.rightEdgeStates+=!!right&&M.edges.has(right);
     r.slottedLeftFaceStates+=M.widths.has(left);r.slottedLeftEdgeStates+=M.edges.has(left);
     for(const n of M.widths.get(left)??[])if(!r.leftFaceSuffixWidths.includes(n))r.leftFaceSuffixWidths.push(n);
     const lefts=M.get(left)??[];r.leftStamps+=lefts.length>0;
     const matches=lefts.filter(y=>y[1]===suffix);r.leftFullSuffix+=matches.length>0;
     for(const [f,l,status,g] of matches){
      r.status[status]=(r.status[status]??0)+1;
      if(!g)continue;
      r.ownGuards++;
      const centre=q=>q.slice(0,3).every((v,i)=>v!==null&&v*2n===g.sum[i]);
      const diagonal=q=>q[3]!==null&&q[3]>0n&&q[3]*q[3]===g.ss;
      r.centre+=centre(v);r.diagonal+=diagonal(v);
      if(centre(v)&&diagonal(v))r.evidence.push([j,t,f]);
      for(const [k,q] of tested.entries())r.exact[k]+=centre(q)&&diagonal(q);
     }
     for(const [key,alts] of M)for(const [f,l,status,g] of alts){
      if(!g||(key===left&&l===suffix))continue;
      const z=key===left?0:key===right?1:2;
      r[['sameStampOtherSuffixGuards','rightOtherKeyGuards','wrongKeyGuards'][z]]++;
      for(const [k,q] of tested.entries())
       r.others[z][k]+=q.slice(0,3).every((v,i)=>v!==null&&v*2n===g.sum[i])&&q[3]!==null&&q[3]>0n&&q[3]*q[3]===g.ss;
     }
    }
    r.leftFaceSuffixWidths.sort((a,b)=>a-b);return r;
   }
   out.push({h,i,cfg,code,a,z,x,shortComparators:rr.shortComparators,followingStamp:!!right,own:test(scope),siblings:sib.map(x=>[Number(/Config-(\d+)-Partition/i.exec(x.name)[1]),test(parsed(x))])});
  }
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
