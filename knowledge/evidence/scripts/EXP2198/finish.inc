 for(const r of q){
  const {h,i,c,cfg,a,y,z,cls}=r, ce=phys[i];
  assert(new RegExp('^(?:Contents/)?Config-'+cfg+'$','i').test(ce?.name??''));
  const rf=phys.filter(e=>e.name===ce.name+'-ResolvedFeatures');
  const part=phys.filter(e=>e.name===ce.name+'-Partition'||(cfg===0&&/^(?:Contents\/)?Partition$/i.test(e.name)));
  assert.equal(rf.length,1);
  const b=read(ce),f=read(rf[0]),literal=b.subarray(a,y);
  assert(b.subarray(a+6,y).toString('ascii')===cls&&b.readUInt16LE(y)===0&&y+2===z);
  function key(b,p){return b.readUInt32LE(p+4)+':'+b.readUInt32LE(p+8);}
  const k=key(b,z),expected=types.get(cls);
  if(z+24>b.length)continue;
  function suffix(b,p){return [0,4,8].map(d=>b.readInt32LE(p+12+d));}
  const eq=(a,b)=>a.length===b.length&&a.every((x,j)=>x===b[j]);
  const V=suffix(b,z);
  const matches=[];
  for(let p=f.indexOf(literal);p>=0;p=f.indexOf(literal,p+1)){
    const t=p+literal.length;
    if(t+26>f.length||f.readUInt16LE(t)!==0||key(f,t+2)!==k)continue;
    matches.push([p,t+2,eq(suffix(f,t+2),V)]);
  }
  const mark=Buffer.alloc(16);
  mark.writeDoubleLE(1e100,0);mark.writeDoubleLE(1e100,8);
  const anchorMatches=[];
  for(let p=f.indexOf(mark);p>=0;p=f.indexOf(mark,p+1)){
   const t=p-20;
   if(t<2||p+18>f.length||f.readUInt16LE(p+16)!==0)continue;
   const w0=f.readUInt32LE(t),w1=f.readUInt32LE(t+4),wn=f.readUInt32LE(t+8);
   if(!((w0===1&&w1===0)||(w0===0xffffffff&&w1===0xffffffff))||wn<1||wn>4096)continue;
   for(let j=t+38;j+16<=f.length;j+=20){
    const a=f.readUInt16LE(j),b=f.readUInt16LE(j+4),d=f.readUInt16LE(j+6);
    if(a<0x8000||a===0xffff||f.readUInt16LE(j+2)!==0||b<0x8000||b===0xffff||d>=0x7fff)break;
    if(key(f,j+4)===k)anchorMatches.push([j+4,j+28<=f.length&&eq(V,suffix(f,j+4))]);
   }
  }
  const states=part.length===1?parsed(part[0]):[];
  let ownedKey=0,expectedKey=0,primary=0,rollback=0,laterBase=0,shifted=0,wrongType=0;
  for(const [j,step,M]of states){
    const candidates=M.get(k)??[];
    if(candidates.length)ownedKey++;
    if(candidates.some(w=>w[1]===expected))expectedKey++;
    if(candidates.some(w=>w[1]!==expected&&eq(w[3],V)))wrongType++;
    if(candidates.some(w=>w[1]===expected&&eq(w[3],V))){
      if(step!==null)rollback++;else if(j===0)primary++;else laterBase++;
    }
    for(const d of [-4,-2,2,4])
      if(z+d>=0&&z+d+24<=b.length)
        shifted+=candidates.some(w=>w[1]===expected&&eq(w[3],suffix(b,z+d)));
  }
  out.push({h,i,c,cfg,a,y,z,cls,rf:[phys.indexOf(rf[0]),hash(f)],part:part.length,partId:part.length===1?[phys.indexOf(part[0]),hash(read(part[0]))]:null,states:states.length,ownedKey,expectedKey,primary,rollback,laterBase,shifted,wrongType,matches,anchorMatches});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
