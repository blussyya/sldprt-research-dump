// Exact references for blend 15483 (faces 13093, 13171): a 2 mm ball between offset15507 (15506 by
// 3.5 mm) and the crease 15482 (the radius-0 blend of offset15921 and bspline15500).
//   crease K   = offset15921 x bspline15500, in parameters (twoOffsets with the B-surface at 0)
//   spine      = offset15478 (15506 by 1.5 mm) at 2 mm from K, in parameters (offsetCrease)
//   contact 0  = 15506(u,v) + s0 n, s0 the signed 3.5 mm;  contact 1 = the crease point
// Offsets' signs from Parasolid's chart points. Polylines are cached in this folder.
const g=require('./geo'),X=require('./exact'),S=require('./spines'),fs=require('fs');
module.exports=(L,opts)=>{opts=opts||{};
  const b=L.face(13171).surface,cr=b.surfaces[1],K=S.twoOffsetsOf(cr.spine,'ab');
  const sp=b.spine,A=sp.surfaces[0];if(A.type!=='offset'||A.basis!==b.surfaces[0].basis)throw Error('spine surface A is not an offset of support 0 basis');
  const sA=S.signedOffset(A.basis,A.d,sp.chart,'ab');
  const s0=sA*Math.abs(b.surfaces[0].d)/Math.abs(A.d);
  const C=X.offsetCrease({b:A.basis,s:sA},K,Math.abs(b.range[0]),'ab');
  const cache=__dirname+'/spineB-cache.json';
  let kpoly,spoly;
  if(fs.existsSync(cache)&&!opts.fresh){const j=JSON.parse(fs.readFileSync(cache));kpoly=j.kpoly;spoly=j.spoly;}
  else{
    kpoly=S.polyline(K,cr.spine.chart[0],cr.spine.chart[cr.spine.chart.length-1],2e-4).map(q=>({x:q.x,c:q.c}));
    // spine seed: foot on 15506 and the nearest crease point
    const p0=sp.chart[0];const near=p=>kpoly.reduce((a,q)=>g.dist(q.c,p)<g.dist(a.c,p)?q:a,kpoly[0]);
    const fa=g.footS(A.basis,p0,'ab',null,0.3);const seed=[fa.u,fa.v,...near(p0).x];
    spoly=S.polyline(C,p0,sp.chart[sp.chart.length-1],2e-4,seed).map(q=>({x:q.x,c:q.c}));
    fs.writeFileSync(cache,JSON.stringify({kpoly,spoly}));}
  const st=(Cv,x)=>{const q=Cv.solve(null,null,null);return q;};
  // states rebuilt from cached parameters (re-solved to be safe)
  const rebuildK=q=>{const T=K.tangent(K.solve(q.c,[1,0,0],q.x));return K.solve(q.c,T,q.x);};
  const contact0=q=>g.add(q.baseA,g.mul(q.na,s0));
  return {b,K,C,sA,s0,kpoly,spoly,contact0,contact1:q=>q.k};
};
