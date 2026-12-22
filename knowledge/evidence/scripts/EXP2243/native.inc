 for(const r of q){
  if(!r.guard)continue;
  const {i,cfg,a,digest}=r,e=phys[i];
  assert(new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(e?.name??''));
  const b=read(e);assert.equal(hash(b),digest);
  const own=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition')||(cfg===0&&/^(?:Contents\/)?Partition$/i.test(x.name)));
  const sib=phys.filter(x=>/(?:^|\/)Config-\d+-Partition$/i.test(x.name)&&!own.includes(x));
  const key=p=>b.readUInt32LE(a+p)+':'+b.readUInt32LE(a+p+4);
  const keys=[-8,20,36].map(key);
  const vals=p=>[b.readInt32LE(a+p),b.readInt32LE(a+p+4)];
  const words=vals(0);
  const fit=(u,x)=>x[3].length===2&&u.every((v,i)=>v===x[3][i]);
  function verify(src){
   const O={total:0,leftNames:0,leftTwo:0,exact:0,primary:0,rollback:0,swapped:0,wrongKey:0,shift:[0,0,0,0],middleNames:0,middlePrimary:0,middleRollback:0,middleShift:[0,0,0,0],middleMix:[0,0],middleMixEligible:0,middleFaceCount:[null,0],middleDistinctSameBody:0,leftTypes:{},middleTypes:{}};
   const faces=new Set();
   for(const [j,g,M] of src.flatMap(parsed)){
    O.total++;
    const [L,Md,Q]=keys.map(k=>M.get(k)??[]);
    O.leftNames+=L.length>0;
    O.leftTwo+=L.some(x=>x[3].length===2);
    O.middleNames+=Md.length>0;
    O.middlePrimary+=Md.length>0&&j===0&&g===null;
    O.middleRollback+=Md.length>0&&g!==null;
    for(const [k,d] of [-4,-2,2,4].entries())O.middleShift[k]+=M.has(key(20+d));
    const [id,sec]=keys[1].split(':');
    const [id0,sec0]=keys[0].split(':');
    if(id!==id0&&sec!==sec0){O.middleMixEligible++;O.middleMix[0]+=M.has(id+':'+sec0);O.middleMix[1]+=M.has(id0+':'+sec);}
    const m=Md.filter(x=>keys[1]!==keys[0]&&L.some(y=>y[5]===x[5]&&y[4]!==x[4]));
    O.middleDistinctSameBody+=m.length>0;
    if(m.length){const n=new Set(m.map(x=>x[4])).size;O.middleFaceCount=[Math.min(O.middleFaceCount[0]??n,n),Math.max(O.middleFaceCount[1],n)];}
    for(const x of m)O.middleTypes[x[1]]=(O.middleTypes[x[1]]??0)+1;
    O.wrongKey+=(keys[1]!==keys[0]&&Md.some(x=>fit(words,x)))||(keys[2]!==keys[0]&&Q.some(x=>fit(words,x)));
    O.swapped+=L.some(x=>fit([...words].reverse(),x));
    for(const [k,p] of [-4,-2,2,4].entries())O.shift[k]+=L.some(x=>fit(vals(p),x));
    const hit=L.filter(x=>fit(words,x));
    if(!hit.length)continue;
    O.exact++;if(j===0&&g===null)O.primary++;if(g!==null)O.rollback++;
    for(const x of hit){O.leftTypes[x[1]]=(O.leftTypes[x[1]]??0)+1;faces.add(x[4]);}
   }
   O.distinctFaceIds=faces.size;
   return O;
  }
  out.push({...r,own:verify(own.length===1?own:[]),siblings:verify(sib),equalWords:words[0]===words[1]});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
