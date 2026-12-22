 function checkedNames(v){
   const N=new Map(v.nodes.map(n=>[n.index,n])),ret=new Map();
   for(const n of v.nodes){
      if(n.type!==81)continue;
      const d=N.get(n.values.definition),id=N.get(d?.values.identifier),k=id?.values.string;
      if(d?.type!==80||id?.type!==79||!['FACE_ID_2001','EDGE_ID_2001'].includes(k))continue;
      const f=N.get(n.values.owner),x=N.get(n.values.fields?.[2]),w=x?.values.values;
      if(f?.type!==(k==='FACE_ID_2001'?14:16)||x?.type!==82||!Array.isArray(w)||w.length<5)continue;
      const owner=f.type===14?whichBody(f,N):f.values.owner;
      if(N.get(owner)?.type!==12)continue;
      const key=w[1]+':'+(w[2]>>>0);
      const a=ret.get(key)??new Set();a.add(owner);ret.set(key,a);
   }
   return ret;
 }
 function primary(src){
   const buf=read(src),p=P.sections(buf,0,codec);
   if(p.error||p.out[0]?.kind!=='partition')return null;
   const bytes=Buffer.from(p.out[0].body),v=XT.parse(bytes,true);
   if(v.error||!v.terminated||v.total!==v.consumed)return null;
   const N=new Map(v.nodes.map(n=>[n.index,n])), names=checkedNames(v);
   const metadata=new Map(v.nodes.filter(x=>x.type===12).map(x=>[x.index,rawBodyWords(v,bytes,x.index)]));
   return {digest:hash(bytes),names,metadata};
 }
 for(const [i,L] of groups){
   const e=phys[i],m=/(?:^|\/)Config-(\d+)-ResolvedFeatures$/i.exec(e?.name??'');assert(m);
   const cfg=+m[1], b=read(e), digest=hash(b);
   const own=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition')||
        (cfg===0&&phys.filter(x=>/(?:^|\/)Config-\d+-ResolvedFeatures$/i.test(x.name)).length===1&&/^(?:Contents\/)?Partition$/i.test(x.name)));
   const perConfig=phys.filter(x=>/(?:^|\/)Config-\d+-Partition$/i.test(x.name)&&!own.includes(x));
   const current=own.length===1?primary(own[0]):null;
   const other=perConfig.map(primary).filter(Boolean);
   for(const [c,a,end] of L){
      let z=end;
      if(z===null){
         const matches=[8,12,16,20].map(d=>a+d).filter(k=>prefix(b,k));
         if(matches.length!==1||![12,16].includes(matches[0]-a))continue;
         z=matches[0];
      }
      const left=identity(b,a-16),right=identity(b,z+40);
      const rr={h,i,c,cfg,a,z,digest,guard:!!left&&prefix(b,z),rightNamed:!!right,
          shiftedRight:ss.map(d=>Number(prefix(b,z+d))),sameName:!!left&&!!right&&left.slice(0,2).join(':')===right.slice(0,2).join(':')};
      out.push(rr);
      if(!rr.guard||!current)continue;
      rr.nativeFrame=current.digest;rr.siblingFrames=other.length;
      const K=left.slice(0,2).join(':'), Q=right?.slice(0,2).join(':')??'';
      const Ml=current.names.get(K)??new Set(),Mr=current.names.get(Q)??new Set();
      rr.leftBodyCount=Ml.size;rr.rightBodyCount=Mr.size;
      rr.bothBodyCount=[...Ml].filter(x=>Mr.has(x)).length;
      const words=new Map(Array.from({length:z-a-3},(_,j)=>[j,b.readInt32LE(a+j)]));
      const pair=(x,y)=>{
        if(x===null||y===null||x<=1||y<=1||x===y)return [];
        return [...words].filter(([p,w])=>w===x&&words.get(p+4)===y||w===y&&words.get(p+4)===x).map(([p])=>p);
      };
      function matches(subject,ids){
          return [...ids].flatMap(id=>{const [atom,mod]=subject.metadata.get(id);
             return pair(atom,mod);
          });
      }
      rr.leftPairs=matches(current,Ml);
      rr.rightPairs=matches(current,Mr);
      rr.otherOwnPairs=matches(current,[...current.metadata.keys()].filter(k=>!Ml.has(k)&&!Mr.has(k)));
      rr.siblingPairs=other.reduce((v,x)=>v+matches(x,new Set([...x.names.get(K)??[],...x.names.get(Q)??[]])).length,0);
      rr.leftBothWordsAvailable=[...Ml].some(k=>{const [x,y]=current.metadata.get(k);return x!==null&&y!==null&&x>1&&y>1&&x!==y;});
      rr.distinctLeftAtomWord=[...Ml].some(k=>{const [x]=current.metadata.get(k);return x!==null&&x>1&&[...words.values()].includes(x);});
      rr.positiveShifted=rr.leftPairs.reduce((v,p)=>v+ss.filter(d=>words.get(p)===words.get(p+d)&&words.get(p+4)===words.get(p+d+4)).length,0);
      rr.leftDocIsZero=left[2]===0;
   }
 }
}
assert.equal(input.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
