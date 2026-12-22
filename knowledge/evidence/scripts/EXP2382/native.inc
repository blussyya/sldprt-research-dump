 for(const r of q){
  if(!r.guard)continue;
  const {i,cfg,a,z,p,digest}=r,e=phys[i];
  assert(new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(e?.name??''));
  const b=read(e); assert.equal(hash(b),digest);
  const own=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition')||(cfg===0&&/^(?:Contents\/)?Partition$/i.test(x.name)));
  const sib=phys.filter(x=>/(?:^|\/)Config-\d+-Partition$/i.test(x.name)&&!own.includes(x));
  const k=x=>b.readUInt32LE(x)+':'+b.readUInt32LE(x+4);
  const l=k(a-8), m=k(p+8);
  const atom=b.readUInt32LE(z+9); assert.equal(atom,b.readUInt32LE(z+13));
  const [li,ls]=l.split(':'),[mi,ms]=m.split(':');
  const wrong=[mi+':'+ls,li+':'+ms];
  const shifted=[-4,-2,2,4].map(j=>k(p+8+j));
  function verify(source){
   const C={views:0,primary:0,earlier:0,left:0,middle:0,both:0,oneBody:0,oneBodyDistinctFace:0,rightAtom:0,rightAtomRejected:0,shift:[0,0,0,0],mixed:[0,0]};
   const middleTypes={};
   for(const [j,g,M] of source.flatMap(parsed)){
    C.views++;
    const L=M.get(l)??[], T=M.get(m)??[];
    C.left+=L.length>0; C.middle+=T.length>0; C.both+=L.length>0&&T.length>0;
    const eligible=T.filter(t=>L.some(y=>t[5]===y[5]&&t[4]!==y[4]));
    C.oneBody+=T.some(t=>L.some(y=>t[5]===y[5]));
    C.oneBodyDistinctFace+=eligible.length>0;
    C.rightAtom+=eligible.some(x=>M.atoms.get(x[5])===atom);
    C.rightAtomRejected+=eligible.length>0&&!eligible.some(x=>M.atoms.get(x[5])===atom);
    C.primary+=eligible.length>0&&j===0&&g===null;
    C.earlier+=eligible.length>0&&g!==null;
    for(const t of eligible)middleTypes[t[1]]=(middleTypes[t[1]]??0)+1;
    const check=key=>(M.get(key)??[]).some(t=>L.some(y=>t[5]===y[5]&&t[4]!==y[4]));
    shifted.forEach((key,j)=>C.shift[j]+=check(key)); wrong.forEach((key,j)=>C.mixed[j]+=check(key));
   }
   return {counts:C,middleTypes};
  }
  out.push({...r,own:verify(own.length===1?own:[]),siblings:verify(sib),ownArchives:own.length,siblingArchives:sib.length});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.p-b.p)));
