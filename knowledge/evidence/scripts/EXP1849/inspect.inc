 function trimScope(f,q,t,sp,h,face,e){
   function sense(n){
      const s=span(n,'sense');assert(s?.kind==='c'&&s.end===s.start+1&&s.start>=n.start&&s.end<=n.end);
      const a=String.fromCharCode(xt[s.start]);assert((a==='+'||a==='-')&&a===s.value&&a===n.values.sense);return a;
   }
   const loop=to(f,'loop'),first=to(loop,'fin'),chain=[],seen=new Set();let v=first;
   while(!seen.has(v.index)){
      seen.add(v.index);const next=to(v,'forward'),prev=to(v,'backward'),edge=to(v,'edge');
      assert(ptr(v,'loop')===loop.index&&ptr(next,'backward')===v.index&&ptr(prev,'forward')===v.index);
      chain.push([v.index,edge?.index??null,sense(v),ptr(v,'vertex')]);v=next;
   }
   assert(v.index===first.index&&seen.has(f.index)&&ptr(loop,'face')===face.index&&ptr(face,'surface')===h.index);
   const c=to(sp,'b_curve'),n=to(c,'nurbs');assert(c?.type===134&&n?.type===136);
   const C=to(n,'bspline_vertices'),K=to(n,'knots'),M=to(n,'knot_mult');
   assert(C?.type===45&&K?.type===128&&M?.type===127);
   const flags=['periodic','closed','rational'].map(k=>rawNum(n,k,'l'));
   const arr=[rawReal(C,'vertices','f'),rawReal(K,'knots','f'),rawNum(M,'mult','n')];
   const shape=['degree','vertex_dim','n_vertices','n_knots'].map((k,i)=>rawNum(n,k,i<2?'n':'d'));
   const ends=['parm_1','parm_2'].map(k=>rawReal(t,k,'f'));
   const xyz=['point_1','point_2'].map(k=>rawReal(t,k,'v'));
   let H;
   if(h.name==='B_SURFACE'){
      const s=to(h,'nurbs'),d=to(h,'data'),C=to(s,'bspline_vertices');
      assert(s?.type===126&&d?.type===125&&C?.type===45);
      H={c:rawReal(C,'vertices','f'),dim:rawNum(s,'vertex_dim','n'),rational:rawNum(s,'rational','l'),
       axes:['u','v'].map(a=>{
         const K=to(s,a+'_knots'),M=to(s,a+'_knot_mult');
         assert(K?.type===128&&M?.type===127);
         return {p:rawNum(s,a+'_degree','n'),n:rawNum(s,'n_'+a+'_vertices','d'),nk:rawNum(s,'n_'+a+'_knots','d'),
           K:rawReal(K,'knots','f'),M:rawNum(M,'mult','n'),periodic:rawNum(s,a+'_periodic','l'),closed:rawNum(s,a+'_closed','l'),
           original:rawReal(d,'original_'+a+'int','i'),extended:rawReal(d,'extended_'+a+'int','i')};
       })};
   }else{
      assert(h.name==='CYLINDER');
      H=['pvec','axis','x_axis','radius'].map((k,i)=>rawReal(h,k,i===3?'f':'v'));
   }
   return {loop:loop.index,face:face.index,chain,senses:[t,sp,c,h,face].map(sense),flags,shape,ends,xyz,arr,host:H,
           spOriginal:ptr(sp,'original'),spToleranceWord:span(sp,'tolerance_to_original')?rawReal(sp,'tolerance_to_original','f')[2]:null};
 }
