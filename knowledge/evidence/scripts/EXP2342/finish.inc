   const {p}=rr;
   const left=b.readUInt32LE(a-8)+':'+b.readUInt32LE(a-4);
   const atom=b.readUInt32LE(p+11),adj=b.readUInt32LE(p+15);
   assert(z-p===303&&b.subarray(p,p+19).equals(b.subarray(p+112,p+131))&&atom>0&&atom<65536);
   const S0=[-4,-2,2,4].map(d=>[b.readUInt32LE(p+11+d),b.readUInt32LE(p+123+d)]);
   function evalStates(states){
    const C={states:states.length,first:0,rolled:0,atomPresent:0,leftNamePresent:0,adjacentIndependent:0,
             namedAtom:0,firstNamed:0,earlierNamed:0,distinctOtherAtom:0,indexOnly:0,
             shift:[0,0,0,0],hits:[]};
    for(const [j,t,M] of states){
     const L=M.get(left)??[];
     const same=L.filter(x=>x[1]!==null&&x[2]===atom);
     const good=[...M.atoms].filter(([,s])=>s.size===1&&s.has(atom));
     C.first+=j===0&&t===null;C.rolled+=t!==null;
     C.atomPresent+=good.length>0;
     C.leftNamePresent+=L.length>0;
     C.distinctOtherAtom+=L.some(x=>x[2]!==null&&x[2]!==atom);
     C.adjacentIndependent+=adj>0&&adj!==atom&&L.some(x=>x[2]===adj);
     C.indexOnly+=L.some(x=>x[1]===atom&&x[2]!==atom);
     C.shift=C.shift.map((x,k)=>x+L.some(y=>y[2]!==null&&S0[k].every(v=>v===y[2])));
     if(same.length){
      assert(good.length>0);
      C.namedAtom++;C.firstNamed+=j===0&&t===null;C.earlierNamed+=t!==null;
      C.hits.push([j,t,[...new Set(same.map(x=>x[1]))],same.length,good.length]);
     }
    }
    return C;
   }
   out.push({h,i,cfg,code,a,z,p,digest:dg,adjacent:adj===0?'zero':adj===atom?'repeat':'distinct',
               own:evalStates(scope),siblings:sib.map(x=>[Number(/Config-([0-9]+)-Partition/i.exec(x.name)[1]),evalStates(parsed(x))])});
  }
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
