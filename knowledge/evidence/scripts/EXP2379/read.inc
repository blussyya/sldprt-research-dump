 const raw=(n,k,d)=>{
   assert(n);rawNode(n);
   const p=span(n,k);
   assert(p&&p.start>=n.start&&p.end<=n.end&&p.end-p.start===d);
   return xt.subarray(p.start,p.end);
 };
 const node=(n,k,t)=>{const b=N.get(pointer(n,k)?.value);return b?.name===t?b:null;};
 const expected={
   original:['PLANE','CONE'],
   net:['CYLINDER','CONE']
 }[process.env.MODE];
 const out=[];
 for(const I of g.nodes.filter(n=>n.name==='INTERSECTION')){
   const supports=span(I,'surface');
   if(supports?.kind!=='p'||I.values.surface?.length!==2)continue;
   let at=supports.start;
   const S=I.values.surface.map(n=>{const p=ptr(at);assert.equal(p?.[0],n);at+=p[1];return N.get(n);});
   assert.equal(at,supports.end);
   if(!S.every((n,j)=>n?.name===expected[j]))continue;
   const C=node(I,'chart','CHART'),L=node(I,'start','LIMIT'),R=node(I,'end','LIMIT');
   if(!C||!L||!R||!owned(C,I,'chart'))continue;
   if(![L,R].every(n=>raw(n,'type',1).toString()==='L'))continue;
   const n=scalar(C,'chart_count','d');
   assert(Number.isSafeInteger(n)&&n===C.length&&n>=2);
   const xyz=raw(C,'hvec',24*n),p=raw(L,'hvec',24),q=raw(R,'hvec',24);
   if(xyz.subarray(24*(n-1)).equals(q))continue;
   assert(xyz.subarray(0,24).equals(p)&&Array.from({length:n},(_,j)=>xyz.subarray(24*j,24*(j+1))).every(x=>!x.equals(q)));
   const keys={PLANE:[['pvec',24],['normal',24]],CYLINDER:[['pvec',24],['axis',24],['radius',8]],CONE:[['pvec',24],['axis',24],['radius',8],['sin_half_angle',8],['cos_half_angle',8]]};
   const rawSupport=n=>keys[n.name].map(([k,d])=>raw(n,k,d).toString('hex'));
   const E=node(I,'owner','EDGE'),F=node(E,'fin','FIN'),P=node(F,'other','FIN');
   const direct=E&&node(E,'curve','INTERSECTION')===I&&F&&P&&node(P,'other','FIN')===F&&node(F,'edge','EDGE')===E&&node(P,'edge','EDGE')===E;
   const faces=!direct?[]:[F,P].map(f=>{
     const l=node(f,'loop','LOOP'),face=node(l,'face','FACE');
     if(!l||!face)return null;
     const c=N.get(pointer(face,'surface')?.value);
     const v=node(f,'vertex','VERTEX'),xyz=node(v,'point','POINT');
     const B=node(E,'owner','BODY'),H=node(face,'shell','SHELL'),J=node(H,'region','REGION');
     if(!B||node(J,'body','BODY')!==B||node(v,'owner','BODY')!==B||node(xyz,'owner','VERTEX')!==v)return null;
     return {fin:f.index,face:face.index,support:c?.index??null,words:raw(xyz,'pvec',24).toString('hex')};
   });
   out.push({id:I.index,chart:C.index,count:n,endOffset:span(C,'hvec').end-24,limitOffset:span(R,'hvec').start,
     support:S.map(n=>[n.index,n.name,rawSupport(n)]),observations:[xyz.subarray(24*(n-1)),q,xyz.subarray(24*(n-2),24*(n-1)),p].map(x=>x.toString('hex')),
     chartXYZ:Array.from({length:n},(_,j)=>xyz.subarray(j*24,(j+1)*24).toString('hex')),
     chartWords:['base_parameter','base_scale'].map(k=>raw(C,k,8).toString('hex')),
     edge:direct?E.index:null,faces});
 }
 return {cases:out};
}
