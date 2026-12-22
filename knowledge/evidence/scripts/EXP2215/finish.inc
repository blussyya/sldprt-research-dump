 for(const r of q){
  const {i,cfg,a,z,root,digest}=r,e=phys[i];
  if(!new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(e?.name??''))throw Error('wrong RF');
  const b=read(e);assert.equal(hash(b),digest);assert.equal(z-a,20);
  const part=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition')||(cfg===0&&/^(?:Contents\/)?Partition$/i.test(x.name)));
  const states=part.length===1?parsed(part[0]):[];
  const left=b.readUInt32LE(a-8)+':'+b.readUInt32LE(a-4),right=b.readUInt32LE(a+12)+':'+b.readUInt32LE(a+16);
  const v=b.readInt32LE(a), types=new Set(),nodes=new Set();
  let exact=0,shifted=0,wrongSide=0,otherOwner=0,leftName=0,primary=0,rollback=0;
  for(const [j,step,M] of states){
   const A=M.get(left)??[],B=M.get(right)??[];
   leftName+=A.length>0;
   const hits=A.filter(x=>x[3][0]===v);
   if(hits.length){
    exact++; if(step===null&&j===0)primary++; if(step!==null)rollback++;
    for(const x of hits){types.add(x[1]);nodes.add(x[2]);}
   }
   for(const d of [-4,-2,2,4])shifted+=A.some(x=>x[3][0]===b.readInt32LE(a+d));
   if(left!==right)wrongSide+=B.some(x=>x[3][0]===v);
   otherOwner+=Array.from(M).some(([k,rows])=>k!==left&&rows.some(x=>x[3][0]===v));
  }
  out.push({...r,part:part.length,states:states.length,exact,shifted,wrongSide,otherOwner,leftName,primary,rollback,types:[...types].sort(),nativeFaceCount:nodes.size});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
