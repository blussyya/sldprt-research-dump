 for(const r of q){
  const {i,cfg,a,z,digest}=r,e=phys[i];
  assert(new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(e?.name??''));
  const b=read(e);assert.equal(hash(b),digest);assert.equal(z-a,20);
  const part=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition')||(cfg===0&&/^(?:Contents\/)?Partition$/i.test(x.name)));
  const states=part.length===1?parsed(part[0]):[];
  const key=x=>b.readUInt32LE(x)+':'+b.readUInt32LE(x+4);
  const left=key(a-8),right=key(a+12),v=b.readInt32LE(a);
  const leftId=b.readUInt32LE(a-8),rightId=b.readUInt32LE(a+12),rightSecond=b.readUInt32LE(a+16);
  const leftSecond=b.readUInt32LE(a-4);
  let independent=0,rightOnly=0,sameBody=0,distinctFace=0,primary=0,rollback=0,shifted=0,wrongTime=0,wrongId=0,foreignBody=0,leftShifted=0,wrongSide=0,leftExact=0;
  const bodies=new Set(), rightFaces=new Set();
  for(const [j,step,M] of states){
   const A=(M.get(left)??[]).filter(x=>x[3][0]===v),B=M.get(right)??[];
   for(const d of [-4,-2,2,4])shifted+=M.has(key(a+12+d));
   for(const d of [-4,-2,2,4])leftShifted+=(M.get(left)??[]).some(x=>x[3][0]===b.readInt32LE(a+d));
   if(left!==right)wrongSide+=B.some(x=>x[3][0]===v);
   leftExact+=A.length>0;
   if(rightId!==leftId&&rightSecond!==leftSecond){
    wrongTime+=M.has(rightId+':'+leftSecond);
    wrongId+=M.has(leftId+':'+rightSecond);
   }
   if(!B.length)continue;
   rightOnly++;
   if(!A.length||left===right)continue;
   independent++;
   const hits=B.filter(w=>A.some(u=>u[5]===w[5]&&u[4]!==w[4]));
   foreignBody+=B.some(w=>!A.some(u=>u[5]===w[5]));
   sameBody+=B.some(w=>A.some(u=>u[5]===w[5]));
   if(!hits.length)continue;
   distinctFace++;
   if(step===null&&j===0)primary++;
   if(step!==null)rollback++;
   for(const w of hits){bodies.add(j+':'+step+':'+w[5]);rightFaces.add(w[2]);}
  }
  out.push({...r,part:part.length,states:states.length,distinctKey:left!==right,distinctFeature:leftId!==rightId,distinctSecond:leftSecond!==rightSecond,
     independent,rightOnly,sameBody,distinctFace,primary,rollback,shifted,wrongTime,wrongId,foreignBody,leftShifted,wrongSide,leftExact,
     rightFaceIds:rightFaces.size,bodyStateCount:bodies.size});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
