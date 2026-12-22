 const get=(node,k,t)=>{
  const q=N.get(pointer(node,k)?.value);
  return !t||q?.name===t?q:null;
 };
 const raw=(n,k,d)=>{
   if(!n)return null;
   rawNode(n);const p=span(n,k);
   return p&&p.start>=n.start&&p.end<=n.end&&p.end-p.start===d?xt.subarray(p.start,p.end):null;
 };
 const hit=[];
 for(const I of g.nodes.filter(n=>n.name==='INTERSECTION')){
   const sp=span(I,'surface');
   if(sp?.kind!=='p'||I.values.surface?.length!==2)continue;
   let at=sp.start;
   const S=I.values.surface.map(u=>{const p=ptr(at);assert.equal(p?.[0],u);at+=p[1];return N.get(u);});
   assert.equal(at,sp.end);
   if(S.map(n=>n?.name).sort().join('/')!=='CONE/CYLINDER')continue;
   const C=get(I,'chart','CHART');
   if(!C||!owned(C,I,'chart'))continue;
   const n=scalar(C,'chart_count','d');
   if(!Number.isSafeInteger(n)||n<1||C.length!==n)continue;
   const xyz=raw(C,'hvec',24*n);
   if(!xyz)continue;
   const base={curve:I.index,chart:C.index,chartCount:n,ordered:S.map(s=>[s.index,s.name])};
   const data={CYLINDER:[['pvec',24],['axis',24],['radius',8]],
               CONE:[['pvec',24],['axis',24],['radius',8],['sin_half_angle',8],['cos_half_angle',8]]};
   const sv=S.map(b=>data[b.name].map(([k,d])=>raw(b,k,d)?.toString('hex')));
   if(sv.some(q=>q.some(v=>!v))){hit.push({...base,reason:'support width'});continue;}
   const E=get(I,'owner','EDGE');base.edge=E?.index??null;
   if(!E||get(E,'curve')!==I){hit.push({...base,reason:'not direct EDGE',sv});continue;}
   const F=get(E,'fin','FIN'),Q=get(F,'other','FIN');
   const B=get(E,'owner','BODY');
   if(!F||!Q||!B||F===Q||get(F,'edge')!==E||get(Q,'edge')!==E||get(Q,'other')!==F||
       F.values.curve!==0||Q.values.curve!==0){
      hit.push({...base,reason:'unverified selected FIN pair or alternate trim',sv});continue;
   }
   const link=[F,Q].map(f=>{
      const L=get(f,'loop','LOOP'),H=get(L,'face','FACE');
      const U=get(H,'shell','SHELL'),R=get(U,'region','REGION');
      const t=get(H,'surface');
      if(!L||!H||!U||!R||get(R,'body')!==B||!S.includes(t))return null;
      const V=get(f,'vertex','VERTEX'),P=get(V,'point','POINT');
      const p=raw(P,'pvec',24);
      if(!V||!P||!p||get(V,'owner')!==B||get(P,'owner')!==V)return null;
      return [f.index,L.index,H.index,t.index,V.index,P.index,p.toString('hex')];
   });
   if(link.some(z=>!z)||new Set(link.map(q=>q[3])).size!==2){
      hit.push({...base,reason:'two actual supports and owned points not established',sv});continue;
   }
   const l0=get(I,'start','LIMIT'),l1=get(I,'end','LIMIT');
   function l(n){const q=raw(n,'type',1);return q?.toString()==='L'?raw(n,'hvec',24)?.toString('hex'):null;}
   const [a,b]=[l(l0),l(l1)];
   const terminals=[xyz.subarray(0,24).toString('hex'),xyz.subarray(24*(n-1)).toString('hex')];
   assert(link.length===2);
   hit.push({...base,reason:'verified pair',sv,body:B.index,fins:link,
             limits:[a??null,b??null],terminals});
 }
 return {hit};
}
