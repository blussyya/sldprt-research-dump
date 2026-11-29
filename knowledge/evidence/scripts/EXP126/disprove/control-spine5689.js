// Control: the exact spine of blend 4584 marched in parameters must pass through Parasolid's chart
// points (each solved in the plane through the chart point normal to the spine there).
const g=require('./geo'),X=require('./exact'),S=require('./spines'),L=require('./load')();
for(const fid of [2664,13194]){
const b=L.face(fid).surface,sp=b.spine;
const C=S.twoOffsetsOf(sp,'ab');
console.log('face',fid,'offsets',sp.surfaces.map(q=>q.basis.node),'signed',C.A.s,C.B.s);
const t=Date.now();
const poly=S.polyline(C,sp.chart[0],sp.end.p,2e-5);
console.log(' marched',poly.length,'points in',(Date.now()-t)/1000,'s; max residual',Math.max(...poly.map(q=>q.res)).toExponential(2),'gap',Math.max(...poly.map(q=>q.gap)).toExponential(2));
// each chart point: nearest exact spine point
const pts=[...sp.chart,sp.start.p];
for(const [i,P] of pts.entries()){let bi=0,bd=Infinity;poly.forEach((q,k)=>{const d=g.dist(q.c,P);if(d<bd){bd=d;bi=k;}});
  const n=X.nearest(C,P,poly[bi]);console.log(' point',i<sp.chart.length?'chart'+i:'start T','distance to exact spine',n.d.toExponential(2),'res',n.res.toExponential(1),'regions',n.state.outA||'in',n.state.outB||'in');}
// how far past the ranges does the spine go?
const reg={};for(const q of poly){const k=(q.outA||'in')+'/'+(q.outB||'in');reg[k]=(reg[k]||0)+1;}console.log(' regions along spine (A/B):',JSON.stringify(reg));
}
