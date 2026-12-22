   const {tail,zeroDoc}=rr;
   const left=b.readUInt32LE(a-8)+':'+b.readUInt32LE(a-4);
   const atom=b.readUInt32LE(z+9),first=b.readInt32LE(a);
   assert(atom>0&&atom===b.readUInt32LE(z+13)&&first>0&&first<65536&&zeroDoc===(b.readUInt16LE(a-10)===0));
   const S0=[-4,-2,2,4].map(d=>b.readInt32LE(a+d));
   const high=v=>v>=32768&&v<65535;
   const rightAt=tail+38;
   const right=rightAt+16<=b.length&&high(b.readUInt16LE(rightAt))&&b.readUInt16LE(rightAt+2)===0&&
     high(b.readUInt16LE(rightAt+4))&&b.readUInt16LE(rightAt+6)<32767?
      b.readUInt32LE(rightAt+8)+':'+b.readUInt32LE(rightAt+12):null;
   function evalStates(states){
    const C={states:states.length,primary:0,rolled:0,anyStamp:0,ownedSameAtom:0,oneSuffixEligible:0,
             sameAtomExact:0,rightWithoutLeftExact:0,sameStampOtherAtomExact:0,widerFirstWord:0,
             competingOnSameAtom:0,shift:[0,0,0,0],hits:[]};
    for(const [j,t,M] of states){
     C.primary+=j===0&&t===null;C.rolled+=t!==null;
     const L=M.get(left)??[];
     const same=L.filter(x=>x[1]!==null&&x[2]===atom);
     C.anyStamp+=L.length>0;
     C.ownedSameAtom+=same.length>0;
     const S=same.filter(x=>x[4].length===1);
     C.oneSuffixEligible+=S.length>0;
     const hit=S.filter(x=>x[4][0]===first),alts=S.filter(x=>x[4][0]!==first);
     C.sameStampOtherAtomExact+=L.some(x=>x[2]!==null&&x[2]!==atom&&x[4].length===1&&x[4][0]===first);
     C.rightWithoutLeftExact+=right!==left&&(M.get(right)??[]).some(x=>x[2]===atom&&x[4].length===1&&x[4][0]===first);
     C.widerFirstWord+=same.some(x=>x[4].length>1&&x[4][0]===first);
     C.competingOnSameAtom+=hit.length>0&&alts.length>0;
     C.shift=C.shift.map((x,k)=>x+S.some(y=>y[4][0]===S0[k]));
     if(hit.length){C.sameAtomExact++;C.hits.push([j,t,hit.map(x=>[x[0],x[1],x[3]]),alts.length]);}
    }
    return C;
   }
   out.push({h,i,cfg,code,a,z,zeroDoc,rightSeparate:!!right&&right!==left,
               own:evalStates(scope),siblings:sib.map(x=>[Number(/Config-([0-9]+)-Partition/i.exec(x.name)[1]),evalStates(parsed(x))])});
  }
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
