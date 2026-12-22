 for(const r of q){
  const {i,cfg,a,z,digest}=r,e=phys[i];
  assert(new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(e?.name??''));
  const b=read(e);assert.equal(hash(b),digest);
  const own=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition')||(cfg===0&&/^(?:Contents\/)?Partition$/i.test(x.name)));
  const sib=phys.filter(x=>/(?:^|\/)Config-\d+-Partition$/i.test(x.name)&&!own.includes(x));
  const k=x=>b.readUInt32LE(x)+':'+b.readUInt32LE(x+4);
  const left=k(a-8), middle=k(a+8), right=k(z+4), suffix=[b.readInt32LE(a+16),b.readInt32LE(a+20)];
  assert.equal(left===right,r.sameSideKey);
  const [ml,ms]=middle.split(':');
  const [ll,ls]=left.split(':');
  const sideMixed=[ml+':'+ls,ll+':'+ms];
  function verify(Src){
   const C={views:0,sides:0,sameBody:0,sameFace:0,differentBody:0,differentFaceSameBody:0,uniqueCommonBody:0,uniqueCommonFace:0,
    middle:0,middleOwnSuffix:0,middleBothSides:0,middleOnCommonBody:0,middleOnCommonBodySuffix:0,middleOnCommonBodyDistinctFace:0,
    fullPrimary:0,fullEarlier:0,swapped:0,swapSymmetric:0,swapDistinct:0,swapDistinctCompeting:0,suffixShift:[0,0,0,0],shift:[0,0,0,0],mixed:[0,0],mixedEligible:0};
   const typeCounts={};
   const exact=(t,vs)=>t[3].length===vs.length&&vs.every((x,i)=>x===t[3][i]);
   for(const [j,g,M] of Src.flatMap(parsed)){
    C.views++;
    const L=M.get(left)??[],R=M.get(right)??[],T=M.get(middle)??[];
    C.sides+=L.length>0&&R.length>0;
    const B=new Set(L.filter(x=>R.some(y=>x[5]===y[5])).map(x=>x[5]));
    const F=new Set(L.filter(x=>R.some(y=>x[5]===y[5]&&x[4]===y[4])).map(x=>x[4]));
    C.sameBody+=B.size>0; C.sameFace+=F.size>0;
    C.differentBody+=L.some(x=>R.some(y=>x[5]!==y[5]));
    C.differentFaceSameBody+=L.some(x=>R.some(y=>x[5]===y[5]&&x[4]!==y[4]));
    C.uniqueCommonBody+=B.size===1;
    C.uniqueCommonFace+=F.size===1;
    const owned=T.filter(t=>B.has(t[5]));
    const full=owned.filter(t=>exact(t,suffix));
    C.middle+=T.length>0; C.middleOwnSuffix+=T.some(t=>exact(t,suffix));
    C.middleBothSides+=T.length>0&&L.length>0&&R.length>0;
    C.middleOnCommonBody+=owned.length>0;
    C.middleOnCommonBodySuffix+=full.length>0;
    C.middleOnCommonBodyDistinctFace+=owned.some(t=>L.some(x=>x[5]===t[5]&&x[4]!==t[4])&&R.some(y=>y[5]===t[5]&&y[4]!==t[4]));
    const reverse=owned.filter(t=>exact(t,[...suffix].reverse()));
    C.swapped+=reverse.length>0;
    C.swapSymmetric+=reverse.length>0&&suffix[0]===suffix[1];
    C.swapDistinct+=reverse.length>0&&suffix[0]!==suffix[1];
    C.swapDistinctCompeting+=reverse.length>0&&suffix[0]!==suffix[1]&&full.length>0;
    [-4,-2,2,4].forEach((d,i)=>C.suffixShift[i]+=owned.some(t=>exact(t,[b.readInt32LE(a+16+d),b.readInt32LE(a+20+d)])));
    C.fullPrimary+=full.length>0&&j===0&&g===null; C.fullEarlier+=full.length>0&&g!==null;
    for(const t of full)typeCounts[t[1]]=(typeCounts[t[1]]??0)+1;
    const check=k=>(M.get(k)??[]).some(t=>B.has(t[5])&&exact(t,suffix));
    [-4,-2,2,4].forEach((d,i)=>C.shift[i]+=check(k(a+8+d)));
    if(ml!==ll&&ms!==ls){C.mixedEligible++;sideMixed.forEach((v,i)=>C.mixed[i]+=check(v));}
   }
   return {counts:C,typeCounts};
  }
  out.push({...r,own:verify(own.length===1?own:[]),siblings:verify(sib),siblingArchives:sib.length,ownArchives:own.length});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
