// The contact feet a converter tree computes (fit.js contact -> footOn -> surfaceInverse) at exact
// spine points of blend 4584, against the exact contacts S_i(u_i, v_i) from the parameter solve.
// Run in order along the spine (warm starts as in a fit), then in a shuffled order.
//   R=<tree> node feet-test.js
const R=process.env.R;const g=require('./geo'),S=require('./spines'),L=require('./load')(R),Fit=require(R+'/src/brep/fit');
const b=L.face(2664).surface,sp=b.spine,C=S.twoOffsetsOf(sp,'ab'),poly=S.polyline(C,sp.chart[0],sp.end.p,1e-5);
const iA=b.surfaces.indexOf(C.A.b);
const pts=poly.filter((q,k)=>k%2===0);
for(const order of ['along','shuffled']){
  const idx=pts.map((_,k)=>k);if(order==='shuffled'){let s=7;for(let k=idx.length-1;k>0;k--){s=(s*16807)%2147483647;const j=s%(k+1);[idx[k],idx[j]]=[idx[j],idx[k]];}}
  for(const i of [0,1]){const cache=new Map();let worst={d:-1},over=0,t=Date.now();
    for(const k of idx){const q=pts[k],E=i===iA?q.baseA:q.baseB;let P;try{P=Fit.contact(b,i,q.c,cache);}catch(e){P=null;}
      const d=P?g.dist(P,E):Infinity;if(d>1e-8)over++;if(d>worst.d)worst={d,k,reg:(q.outA||'in')+'/'+(q.outB||'in')};}
    console.log(R.split('/').pop(),order,'support',i,'max |converter contact - exact|',worst.d.toExponential(3),'at spine point',worst.k,'of',pts.length,'regions',worst.reg,'| over 1e-8:',over,'|',(Date.now()-t)/1000,'s');}}
