 for(const r of q){
  const {i,cfg,a,z,digest}=r,e=phys[i];
  assert(new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(e?.name??''));
  const b=read(e);assert.equal(hash(b),digest);assert.equal(z-a,20);
  const own=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition')||(cfg===0&&/^(?:Contents\/)?Partition$/i.test(x.name)));
  const sib=phys.filter(x=>/(?:^|\/)Config-\d+-Partition$/i.test(x.name)&&!own.includes(x));
  const key=b.readUInt32LE(a-8)+':'+b.readUInt32LE(a-4),leaf=b.readInt32LE(a);
  const pair=d=>[b.readInt32LE(a+4+d),b.readInt32LE(a+8+d)];
  const eq=(p,x,j)=>p[0]===x[6]&&p[1]===x[j];
  function measure(src){
   const result={states:0,witness:0,primary:0,rollback:0,pairs:[[],[]],faces:0};
   const face=new Set(),ps=[new Set(),new Set()];
   const p=pair(0);
   for(const [j,step,M] of src.flatMap(parsed)){
    result.states++;
    const rows=(M.get(key)??[]).filter(x=>x[3][0]===leaf&&[72,74].includes(x[1]));
    if(rows.length){result.witness++;if(j===0&&step===null)result.primary++;if(step!==null)result.rollback++;}
    for(const x of rows)face.add(x[4]);
    for(const [k,f]of [7,8].entries()){
     const A=rows.filter(x=>x[6]!==null&&x[f]!==null);
     for(const x of A)ps[k].add(x[6]+':'+x[f]);
     result.pairs[k].push([A.length>0,A.some(x=>eq(p,x,f)),A.some(x=>eq([...p].reverse(),x,f)),...[-4,-2,2,4].map(d=>A.some(x=>eq(pair(d),x,f)))].map(Number));
    }
   }
   result.faces=face.size;
   result.distinctPairs=ps.map(x=>x.size);
   result.pairs=result.pairs.map(z=>z.reduce((u,v)=>u.map((x,i)=>x+v[i]),Array(7).fill(0)));
   return result;
  }
  out.push({h:r.h,i,cfg,a,own:measure(own.length===1?own:[]),sib:measure(sib)});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
