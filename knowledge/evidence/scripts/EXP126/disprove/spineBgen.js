// Exact references for a 2 mm-type ball between an offset of a B-surface and a radius-0 crease
// (blend 15483 under faces 13093/13171, and the same construction elsewhere in f666f342: 15498,
// 4178, 4172). Generic version of spineB.js:
//   K      the crease: the crease support's own spine (intersection of its two supports), in parameters
//   spine  the spine's offset surface at distance r from K (offsetCrease)
//   contact on the offset support = basis(u,v) + s0 n, s0 from the support's offset and checked
//          to be r from the spine; contact on the crease = the crease point
// Polylines cached per blend in this folder.
const g=require('./geo'),X=require('./exact'),S=require('./spines'),fs=require('fs');
const same=(a,b)=>a===b||(a.type==='bspline'&&b.type==='bspline'&&JSON.stringify(a.ctrl)===JSON.stringify(b.ctrl)&&JSON.stringify(a.ku)===JSON.stringify(b.ku)&&JSON.stringify(a.kv)===JSON.stringify(b.kv));
module.exports=(L,fid,opts)=>{opts=opts||{};
  const b=L.face(fid).surface,r=Math.abs(b.range[0]);
  const ic=b.surfaces.findIndex(q=>q.type==='blend'&&Math.abs(q.range[0])<1e-12&&Math.abs(q.range[1])<1e-12),io=1-ic;
  const cr=b.surfaces[ic],sup=b.surfaces[io];if(ic<0||sup.type!=='offset')throw Error('not an offset+crease blend');
  const K=S.twoOffsetsOf(cr.spine,'ab');
  const A=b.spine.surfaces.find(q=>q.type==='offset'&&same(q.basis,sup.basis));if(!A)throw Error('spine has no offset of the support basis');
  const sA=S.signedOffset(A.basis,A.d,b.spine.chart,'ab');
  const s0=sA*sup.d/A.d;
  const C=X.offsetCrease({b:A.basis,s:sA},K,r,'ab');
  const cache=__dirname+'/spineB-cache-'+b.node+'.json';
  let kpoly,spoly;
  if(fs.existsSync(cache)&&!opts.fresh){const j=JSON.parse(fs.readFileSync(cache));kpoly=j.kpoly;spoly=j.spoly;}
  else{const kc=cr.spine.chart;
    kpoly=S.polyline(K,kc[0],kc[kc.length-1],2e-4).map(q=>({x:q.x,c:q.c}));
    const sc=b.spine.chart,p0=sc[0],near=p=>kpoly.reduce((a,q)=>g.dist(q.c,p)<g.dist(a.c,p)?q:a,kpoly[0]);
    const fa=g.footS(A.basis,p0,'ab',null,0.3);
    spoly=S.polyline(C,p0,sc[sc.length-1],2e-4,[fa.u,fa.v,...near(p0).x]).map(q=>({x:q.x,c:q.c}));
    fs.writeFileSync(cache,JSON.stringify({kpoly,spoly}));}
  const contactO=q=>g.add(q.baseA,g.mul(q.na,s0)),contactK=q=>q.k;
  const contacts=io===0?[contactO,contactK]:[contactK,contactO];
  // the faces of the crease's supports, and of the offset support: which reference an edge lies on
  const creaseSurfs=cr.surfaces;
  return {b,K,C,sA,s0,r,io,ic,kpoly,spoly,contacts,contactO,contactK,creaseSurfs,sup,same};
};
