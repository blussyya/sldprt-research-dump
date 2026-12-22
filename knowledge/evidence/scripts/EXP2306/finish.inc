 const incoming=new Map();
 for(const n of G.nodes)for(const p of n.pointers){
  if(!incoming.has(p.target))incoming.set(p.target,[]);
  incoming.get(p.target).push([n,p.field]);
 }
 function wordSpan(n,k,kind){
  const p=positions.get(n.index)?.get(n.name+'.'+k);
  assert(p?.kind===kind&&n.start<=p.start&&p.end<=n.end);
  return p;
 }
 const members=new Map(L.bodies(G).map(x=>[x.ptr,x.member]));
 for(const old of q.padded){
  const n=N.get(old.surface),nc=get(n,'nurbs'),data=get(n,'data');
  assert(n?.name==='B_CURVE'&&nc?.name==='NURBS_CURVE'&&nc.index===old.nurbs&&data?.name==='CURVE_DATA');
  const ref=wordSpan(n,'owner','p');
  assert.deepEqual([0,ref.start,ref.end],old.ownerSlot);assert.equal(bytes.readInt16BE(ref.start),1);assert(!N.has(0));
  const re=old.inbound[0],sp=N.get(re[0]),sl=wordSpan(sp,'b_curve','p');
  assert(sp?.name==='SP_CURVE'&&get(sp,'b_curve')===n);
  assert.deepEqual([sl.start,sl.end],re.slice(3));
  assert.deepEqual((incoming.get(n.index)??[]).map(([u,v])=>[u.index,v]),[[sp.index,'b_curve']]);
  const a=get(nc,'knots'),b=get(nc,'knot_mult'),sa=wordSpan(a,'knots','f'),sb=wordSpan(b,'mult','n');
  assert(a.name==='KNOT_SET'&&b.name==='KNOT_MULT');
  assert.deepEqual([a.index,sa.start,sa.end],old.knots);assert.deepEqual([b.index,sb.start,sb.end],old.multiplicities);
  assert(a.length===old.physical&&b.length===old.physical&&literal(nc,'n_knots','d')===old.declared&&literal(nc,'degree','n')===old.degree);
  for(let j=old.declared;j<old.physical;j++){
   assert(bytes.subarray(sa.start+8*j,sa.start+8*j+8).toString('hex')==='c2bc928f996e0000');
   assert.equal(bytes.readInt16BE(sb.start+2*j),0);
  }
  const spSupport=get(sp,'surface'),spOwner=get(sp,'owner');
  const inputs=(incoming.get(sp.index)??[]).map(([u,k])=>[u.index,u.name,k]);
  const rec={h,code:q.code,cfg:q.config,expanded:q.digest,curve:n.index,nurbs:nc.index,
      pad:[old.declared,old.physical],degree:old.degree,sp:sp.index,surface:spSupport?.index??null,
      supportType:spSupport?.name??null,spOwner:spOwner?.name??null,inboundSP:inputs,uses:[]};
  out.push(rec);
  for(const [u,k] of incoming.get(sp.index)??[]){
   if(u.name!=='TRIMMED_CURVE'||k!=='basis_curve')continue;
   assert(get(u,'basis_curve')===sp);
   const owner=get(u,'owner');
   const r={trim:u.index,owner:owner?.index??null,ownerType:owner?.name??null};
   rec.uses.push(r);
   let f,loop,peer,edge,fin;
   if(owner?.name==='FIN'&&get(owner,'curve')===u){
    fin=owner;edge=get(fin,'edge');peer=get(fin,'other');r.role='secondary FIN';
   }else if(owner?.name==='EDGE'&&get(owner,'curve')===u){
    edge=owner;
    const x=get(edge,'fin'),y=get(x,'other');
    const Q=[x,y].filter(v=>v?.name==='FIN'&&get(get(get(v,'loop'),'face'),'surface')===spSupport);
    if(Q.length!==1){r.reason='no unique incident support FIN for primary owner';continue;}
    fin=Q[0];peer=get(fin,'other');r.role='primary EDGE';
   }else{r.reason='no reciprocal typed FIN/EDGE carrier';continue;}
   r.edge=edge?.index??null;r.fin=fin.index;r.peer=peer?.index??null;
   if(edge?.name!=='EDGE'||peer?.name!=='FIN'||fin===peer||get(peer,'other')!==fin||
      get(peer,'edge')!==edge||![fin,peer].includes(get(edge,'fin'))){r.reason='no exact reciprocal EDGE FIN pair';continue;}
   loop=get(fin,'loop');f=get(loop,'face');
   if(loop?.name!=='LOOP'||f?.name!=='FACE'||!spSupport||get(f,'surface')!==spSupport||get(spSupport,'owner')!==f){
    r.reason='no exact same FACE support backlink';
    r.failedFaceSupport={observedFACE:f?.name==='FACE'?f.index:null,faceSideSurface:get(f,'surface')?.index??null,
        supportOwner:get(spSupport,'owner')?.index??null,supportOwnerType:get(spSupport,'owner')?.name??null,
        forwardSupportExact:get(f,'surface')===spSupport,reverseSupportExact:get(spSupport,'owner')===f&&f?.name==='FACE'};
    continue;
   }
   r.face=f.index;r.loop=loop.index;
   const B=body(f);
   if(!B||get(edge,'owner')!==B){
    r.reason='no exact same BODY ownership';continue;
   }
   r.body=B.index;r.member=members.get(B.index)??null;
   const LS=cycle(get(f,'loop'),'LOOP','next','face',f);
   const F=cycle(get(loop,'fin'),'FIN','forward','loop',loop,'backward');
   if(!LS?.has(loop.index)||!F?.has(fin.index)||get(get(get(fin,'forward'),'other'),'vertex')!==get(fin,'vertex')){
    r.reason='no exact own FACE and FIN roster';continue;
   }
   const x=pt(fin,B),y=pt(peer,B);
   if(!x||!y||x===y){r.reason='no two unchanged owned FIN points';continue;}
   r.pointIds=[y.index,x.index];r.caseStatus='owned finite trim with native parameter words';
   const K=rawFloat(a,'knots','f'),mult=literal(b,'mult','n');
   r.input={uv:{d:old.degree,n:old.controls,dim:literal(nc,'vertex_dim','n'),nKnots:old.declared,
          periodic:literal(nc,'periodic','l'),rational:literal(nc,'rational','l'),knots:K,mult,
          c:rawFloat(get(nc,'bspline_vertices'),'vertices','f')},
          par:['parm_1','parm_2'].map(k=>rawFloat(u,k,'f')),
          trim:['point_1','point_2'].map(k=>rawFloat(u,k,'v')),
          fin:[y,x].map(p=>rawFloat(p,'pvec','v'))};
   if(spSupport.name==='OFFSET_SURF'){
      const C=get(spSupport,'surface');assert(C);
      const z=wordSpan(spSupport,'surface','p');
      const sense=n=>{
          const v=wordSpan(n,'sense','c');assert(v.end===v.start+1&&String.fromCharCode(bytes[v.start])===n.values.sense);
          assert(['+','-'].includes(n.values.sense));return n.values.sense;
      };
      const ch=wordSpan(spSupport,'check','c');
      assert(ch.end===ch.start+1&&String.fromCharCode(bytes[ch.start])===spSupport.values.check);
      const T=literal(spSupport,'true_offset','l');
      const off=rawFloat(spSupport,'offset','f'),sc=rawFloat(spSupport,'scale','f');
      const owner=get(C,'owner'),peerFace=get(get(peer,'loop'),'face'),peerSurf=get(peerFace,'surface');
      const samePeerBody=body(peerFace)===B;
      const topo=(n,k)=>{const a=get(n,k);return a?[a.index,a.name]:null;};
      r.carrier={offsetSurface:spSupport.index,basis:C.index,basisKind:C.name,basisPointer:[z.start,z.end],
          basisSense:sense(C),offsetSense:sense(spSupport),faceSense:sense(f),
          offsetWord:off,scaleWord:sc,checkByte:bytes[ch.start],trueOffsetByte:T,
          basisOwner:owner?[owner.index,owner.name]:null,peerFace:peerFace?.index??null,
          peerCarrier:peerSurf?[peerSurf.index,peerSurf.name]:null,peerSameBody:samePeerBody};
      if(C.name==='B_SURFACE'){
          r.carrier.children={nurbs:topo(C,'nurbs'),data:topo(C,'data')};
          if((h.startsWith('0739c559')&&[6236,6941].includes(edge.index))||
             (h.startsWith('f666f342')&&[24717,27157].includes(edge.index))){
             const v=inputsToEvaluate(u,sp,{p:x},{p:y},C);assert(v?.surf===C.index);
             r.input.grid=v.grid;
             function tol(n){
                const key='tolerance',a=positions.get(n.index)?.get(n.name+'.'+key);
                if(!a){assert(!Object.hasOwn(n.values,key));return {state:'omitted'};}
                assert(a.kind==='f'&&a.start>=n.start&&a.end===a.start+8&&a.end<=n.end);
                const h=bytes.subarray(a.start,a.end).toString('hex'),q=bytes.readDoubleBE(a.start);
                const isNull=h==='c2bc928f996e0000';
                assert(Object.is(isNull?null:q,n.values[key]));
                return {id:n.index,span:[a.start,a.end],word:h,state:isNull?'literalNull':q>0&&Number.isFinite(q)?'positive':'other'};
             }
             r.input.precision={edge:tol(edge),vertex:[tol(get(peer,'vertex')),tol(get(fin,'vertex'))],face:tol(f)};

          }
      }
      if(C.name==='SWEPT_SURF')r.carrier.children={section:topo(C,'section')};
      if(C.name==='PLANE')r.carrier.plane=['pvec','normal','x_axis'].map(k=>rawFloat(C,k,'v'));
      if(C.name==='CYLINDER')r.carrier.cylinder=[...['pvec','axis','x_axis'].map(k=>rawFloat(C,k,'v')),rawFloat(C,'radius','f')];
   }
   if(spSupport.name==='CYLINDER')r.input.cylinder=[...['pvec','axis','x_axis'].map(k=>rawFloat(spSupport,k,'v')),rawFloat(spSupport,'radius','f')];
   if(spSupport.name==='PLANE')r.input.plane=['pvec','normal','x_axis'].map(k=>rawFloat(spSupport,k,'v'));
   if(spSupport.name==='B_SURFACE'){
    const surfInput=inputsToEvaluate(u,sp,{p:x},{p:y});assert(surfInput?.surf===spSupport.index);
    r.input.grid=surfInput.grid;
   }
  }
 }
}
assert.equal(scope.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.curve-b.curve)));
