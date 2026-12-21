function rawFloat(n,k,kind){
 const m=located(n), s=m.spans.get(m.n.index)?.get(n.name+'.'+k);
 assert(s?.kind===kind&&s.start>=m.n.start&&s.end<=m.n.end&&!m.le);
 assert((s.end-s.start)%8===0);
 return [s.start,s.end,m.b.subarray(s.start,s.end).toString('hex')];
}
function literal(n,k,kind){
 const m=located(n),s=m.spans.get(m.n.index)?.get(n.name+'.'+k);
 assert(s?.kind===kind&&!m.le);
 const values=Array.isArray(s.value)?s.value:[s.value],w={d:4,n:2,l:1,u:1}[kind];
 assert(s.end-s.start===w*values.length);
 for(let i=0;i<values.length;i++){
  const p=s.start+w*i,q=w===1?m.b[p]:w===2?m.b.readInt16BE(p):m.b.readInt32BE(p);
  assert(kind==='l'?(q===0||q===1)&&Boolean(q)===values[i]:q===values[i]);
 }
 return s.value;
}
function inputsToEvaluate(t,sp,pf,pr){
 if(sp.name!=='SP_CURVE')return null;
 const s=N.get(ptr(sp,'surface').i), b=N.get(ptr(sp,'b_curve').i);
 if(s?.name!=='B_SURFACE')return null;
 const sc=N.get(ptr(s,'nurbs').i), d=N.get(ptr(s,'data').i), nc=N.get(ptr(b,'nurbs').i);
 assert(sc?.type===126&&d?.type===125&&nc?.type===136);
 const ref=(n,k,type)=>{const p=N.get(ptr(n,k).i);assert(p?.type===type);return p;};
 const grid={controls:rawFloat(ref(sc,'bspline_vertices',45),'vertices','f'),dim:literal(sc,'vertex_dim','n'),
             rational:literal(sc,'rational','l'),axis:[]};
 for(const a of ['u','v']){
  grid.axis.push({periodic:literal(sc,a+'_periodic','l'),degree:literal(sc,a+'_degree','n'),
    nVerts:literal(sc,'n_'+a+'_vertices','d'),nKnots:literal(sc,'n_'+a+'_knots','d'),
    knots:rawFloat(ref(sc,a+'_knots',128),'knots','f'),mults:literal(ref(sc,a+'_knot_mult',127),'mult','n'),
    original:rawFloat(d,'original_'+a+'int','i'),extended:rawFloat(d,'extended_'+a+'int','i')});
 }
 return {surf:s.index,curve:nc.index,grid,uv:{d:literal(nc,'degree','n'),n:literal(nc,'n_vertices','d'),
          dim:literal(nc,'vertex_dim','n'),rational:literal(nc,'rational','l'),periodic:literal(nc,'periodic','l'),
          c:rawFloat(ref(nc,'bspline_vertices',45),'vertices','f'),knots:rawFloat(ref(nc,'knots',128),'knots','f'),
          mult:literal(ref(nc,'knot_mult',127),'mult','n')},
         par:['parm_1','parm_2'].map(k=>rawFloat(t,k,'f')),
         trim:['point_1','point_2'].map(k=>rawFloat(t,k,'v')),
         fin:[pr,pf].map(q=>q?rawFloat(q.p,'pvec','v'):null)};
}

