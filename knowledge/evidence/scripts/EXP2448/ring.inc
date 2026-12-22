 assert.equal(b.length,1);
 const B=b[0], ref=(n,k)=>n?N.get(pointer(n,k)[0]):undefined;
 const G=new Map(), summary={}, records=[], noCarrier={};
 const bump0=(k,n=1)=>summary[k]=(summary[k]??0)+n;
 const same=(x,y)=>x.length===y.length&&new Set(x).size===x.length&&x.every(k=>y.includes(k));
 const describe=(n,fields)=>({node:n.index,type:n.name,fields:Object.fromEntries(fields.map(k=>[k,pointer(n,k)]))});
 const linkKeys=['curve','owner','next_on_curve','previous_on_curve','next','previous','fin'];
 const ld=g.header.littleEndian;
 function vector(n,k){
   const p=spans.get(n.index+':'+n.name+'.'+k);
   assert(p&&p.kind==='v'&&p.end-p.start===24&&p.start>=n.start&&p.end<=n.end);
   return [0,8,16].map(i=>{
      const w0=ld?w.xt.readBigUInt64LE(p.start+i):w.xt.readBigUInt64BE(p.start+i);
      const e=Number((w0>>52n)&2047n),f=w0&((1n<<52n)-1n);
      assert(e<2047&&w0!==0xc2bc928f996e0000n);
      return (w0>>63n?-1n:1n)*(e?((1n<<52n)+f)<<BigInt(e-1):f);
   });
 }
 const sign=x=>x>0n?1:x<0n?-1:0;
 const sub=(a,b)=>a.map((v,i)=>v-b[i]);
 const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n);
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const sense=n=>{
   const p=spans.get(n.index+':'+n.name+'.sense');assert(p&&p.end-p.start===1);
   const x=String.fromCharCode(w.xt[p.start]);assert(['+','-'].includes(x)&&x===n.values.sense);
   return x==='+'?1:-1;
 };
 function pointUse(f,B0){
   const v=ref(f,'vertex'),p=ref(v,'point'),l=ref(f,'loop'),face=ref(l,'face');
   if(v?.name!=='VERTEX'||p?.name!=='POINT'||ref(v,'owner')!==B0||ref(p,'owner')!==v||
      l?.name!=='LOOP'||face?.name!=='FACE')return;
   const s=ref(face,'shell'),r=ref(s,'region');
   if((ref(r,'body')??ref(s,'body'))!==B0)return;
   const head=ref(l,'fin'), seen=new Set();
   let n=head;
   while(n?.name==='FIN'&&!seen.has(n)&&ref(n,'loop')===l&&ref(ref(n,'forward'),'backward')===n){
     seen.add(n);n=ref(n,'forward');
   }
   if(n!==head||!seen.has(f))return;
   const next=ref(f,'forward');
   if(ref(ref(next,'other'),'vertex')!==v)return;
   return {p,v,l,face};
 }
 for(const e of E){
   const cp=pointer(e,'curve'), C=N.get(cp[0]);
   if(!C){noCarrier[cp[1]]=(noCarrier[cp[1]]??0)+1;continue;}
   const arr=G.get(C)??[];arr.push(e);G.set(C,arr);
 }
 for(const [C,list]of G){
   if(list.length===1){
     const e=list[0],ownType=pointer(C,'owner')[1];
     bump0('single:'+C.name);
     bump0('singleOwner:'+C.name+':'+(ref(C,'owner')===e&&ref(e,'owner')===B?'sameBodyDirect':ownType));
     bump0('singleNext:'+C.name+':'+pointer(e,'next_on_curve')[1]);
     bump0('singlePrevious:'+C.name+':'+pointer(e,'previous_on_curve')[1]);
     continue;
   }
   bump0('shared:'+C.name);
   const head=ref(C,'owner'), seq=[];
   let n=head;
   while(n&&list.includes(n)&&!seq.includes(n)&&ref(n,'owner')===B){
     seq.push(n);n=ref(n,'next_on_curve');
   }
   const all=!!head&&same(seq,list);
   const ring=all&&n===head&&seq.every((e,j)=>ref(e,'previous_on_curve')===seq[(j+seq.length-1)%seq.length]);
   const terminated=all&&n===undefined&&pointer(seq.at(-1),'next_on_curve')[1]==='literalNull'&&
      pointer(head,'previous_on_curve')[1]==='literalNull'&&seq.slice(1).every((e,j)=>ref(e,'previous_on_curve')===seq[j]);
   bump0((ring?'ring':terminated?'terminated':'refused')+':'+C.name);
   const ordered=seq.map(x=>x.index);
   const ordinaryNextMatch=seq.filter(e=>ref(e,'next')&&ref(e,'next')===ref(e,'next_on_curve')).length;
   const ordinaryPreviousMatch=seq.filter(e=>ref(e,'previous')&&ref(e,'previous')===ref(e,'previous_on_curve')).length;
   const finContext={reciprocalEdges:0,unoverriddenEdges:0,completeOwnPointPairs:0,nonheadOwnPointPairs:0};
   if(ring||terminated)for(const e of seq){
     const f=ref(e,'fin'),o=ref(f,'other');
     if(f?.name!=='FIN'||o?.name!=='FIN'||f===o||ref(o,'other')!==f||
         ref(f,'edge')!==e||ref(o,'edge')!==e||sense(f)===sense(o))continue;
     finContext.reciprocalEdges++;
     if([f,o].some(j=>pointer(j,'curve')[1]!=='literalNull'))continue;
     finContext.unoverriddenEdges++;
     const a=pointUse(f,B),b=pointUse(o,B);
     if(!a||!b||a.v===b.v)continue;
     finContext.completeOwnPointPairs++;
     finContext.nonheadOwnPointPairs+=Number(e!==head);
   }
   const points=[];
   if((ring||terminated)&&C.name==='LINE'){
     const O=vector(C,'pvec'),D=vector(C,'direction');assert(dot(D,D)>0n);
     for(const e of seq){
       const f=ref(e,'fin'),o=ref(f,'other');
       if(f?.name!=='FIN'||o?.name!=='FIN'||f===o||ref(o,'other')!==f||
          ref(f,'edge')!==e||ref(o,'edge')!==e||sense(f)===sense(o)||
          ![f,o].every(j=>pointer(j,'curve')[1]==='literalNull')){points.push({edge:e.index,refused:'FIN reciprocity or override'});continue;}
       const a=pointUse(f,B),b=pointUse(o,B);
       if(!a||!b||a.v===b.v){points.push({edge:e.index,refused:'own POINT or LOOP incidence'});continue;}
       const Q=vector(a.p,'pvec'),P0=vector(b.p,'pvec');
       const s0=sign(dot(sub(Q,P0),D))*sense(C)*sense(f);
       points.push({edge:e.index,fins:[f.index,o.index],vertices:[a.v.index,b.v.index],points:[a.p.index,b.p.index],
                    faces:[a.face.index,b.face.index],loops:[a.l.index,b.l.index],direction:s0,
                    exact:[Q,P0].map(v=>cross(sub(v,O),D).every(x=>x===0n))});
     }
   }
   records.push({carrier:describe(C,['owner','geometric_owner']),edges:list.map(e=>describe(e,linkKeys)),
                 ordered,ring,terminated,ordinaryNextMatch,ordinaryPreviousMatch,finContext,points});
 }
 const sharing={body:B.index,summary,noCarrier,records};
