 for(const r of q){
  const {i,cfg,a,z,digest,rightId,rightStamp}=r,e=phys[i];
  assert(new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(e?.name??''));
  const b=read(e); assert.equal(hash(b),digest);
  const own=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition')||(cfg===0&&/^(?:Contents\/)?Partition$/i.test(x.name)));
  const sib=phys.filter(x=>/(?:^|\/)Config-\d+-Partition$/i.test(x.name)&&!own.includes(x));
  const k=x=>b.readUInt32LE(x)+':'+b.readUInt32LE(x+4);
  const l=k(a-8), right=rightId+':'+rightStamp;
  const v=b.readInt32LE(a);
  function verify(source){
   const C={views:0,primary:0,earlier:0,left:0,eligible:0,exact:0,competing:0,right:0,shift:[0,0,0,0]};
   const types={},faces=new Set();
   for(const [j,g,M] of source.flatMap(parsed)){
    C.views++;
    const L=M.get(l)??[],E=L.filter(t=>t[3].length===1),F=E.filter(t=>t[3][0]===v);
    C.left+=L.length>0; C.eligible+=E.length>0; C.exact+=F.length>0;
    C.competing+=F.length>0&&E.some(t=>t[3][0]!==v||!F.every(q=>q[5]===t[5]));
    C.right+=right!==l&&(M.get(right)??[]).some(t=>t[3].length===1&&t[3][0]===v);
    C.primary+=F.length>0&&j===0&&g===null; C.earlier+=F.length>0&&g!==null;
    for(const t of F){types[t[1]]=(types[t[1]]??0)+1;faces.add(t[4]+':'+t[5]);}
    [-4,-2,2,4].forEach((d,j)=>C.shift[j]+=E.some(t=>t[3][0]===b.readInt32LE(a+d)));
   }
   return {counts:C,types,faceBodyPairs:faces.size};
  }
  const {rightId:_i,rightStamp:_s,...redacted}=r;
  out.push({...redacted,own:verify(own.length===1?own:[]),siblings:verify(sib),ownArchives:own.length,siblingArchives:sib.length});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
