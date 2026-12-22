 for(const r of q){
  const {i,cfg,a,z,digest}=r,e=phys[i];
  assert(new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(e?.name??''));
  const b=read(e);assert.equal(hash(b),digest);
  const own=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition')||(cfg===0&&/^(?:Contents\/)?Partition$/i.test(x.name)));
  const sib=phys.filter(x=>/(?:^|\/)Config-\d+-Partition$/i.test(x.name)&&!own.includes(x));
  const p=z-14,bytes=d=>b.subarray(p+d,p+d+8).toString('hex');
  const value=b.readDoubleLE(p);
  assert(Number.isFinite(value)&&value>=1e-12&&value<=1);
  const numeric=(x)=>{const b=Buffer.alloc(8);b.writeDoubleLE(x);return b.toString('hex');};
  function check(src){
   const O={states:0,primary:0,rollback:0,jointEdgeVertex:0,onlyEdge:0,onlyVertex:0,matches:{},fields:{}};
   for(const [j,g,scope] of src.flatMap(parsed)){
    O.states++;O.primary+=j===0&&g===null;O.rollback+=g!==null;
    const literal=bytes(0), E=scope.get('EDGE')?.words.has(literal)??false,V=scope.get('VERTEX')?.words.has(literal)??false;
    O.jointEdgeVertex+=E&&V;O.onlyEdge+=E&&!V;O.onlyVertex+=V&&!E;
    for(const [k,x]of scope){
     const A=O.fields[k]??{states:0,stateWithPositive:0,node:0,null:0,missing:0,positive:0,nonpositive:0,other:0};
     A.states++;A.stateWithPositive+=x.positive>0;
     for(const f of ['node','null','missing','positive','nonpositive','other'])A[f]+=x[f];
     O.fields[k]=A;
     const vars=[bytes(0),...[-4,-2,2,4].map(bytes),numeric(value*10),numeric(value/10)];
     const hit=O.matches[k]??Array(vars.length).fill(0);
     for(const [j,v]of vars.entries())hit[j]+=x.words.has(v);
     O.matches[k]=hit;
    }
   }
   return O;
  }
  out.push({...r,own:check(own.length===1?own:[]),sibling:check(sib)});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
