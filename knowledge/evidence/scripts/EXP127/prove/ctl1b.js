// Where on the supports the charts' feet sit: (u, v) against the knot ranges, face 2664.
const R='/home/user/solidworks-converters';
const fs=require('fs'),L=require('./lib');
const F='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const N=require(R+'/src/brep/native').build(require(R+'/src').readBrep(fs.readFileSync(F)).parsed);
const face=N.faces.find(f=>f.id===2664),b=face.surface,sp=b.spine;
for(const s of b.surfaces){const [[u0,u1],[v0,v1]]=L.prange(s);console.log('bspline',s.node,'u',u0,u1,'v',v0,v1);
  for(const q of [sp.start.p,...sp.chart,sp.end.p]){const f=L.foot(s,q);console.log('  ',q.map(x=>x.toFixed(7)).join(','),'u',f.u.toFixed(6),'v',f.v.toFixed(6),'d mm',(f.d*1e3).toFixed(12),'res',f.res.toExponential(1));}}
for(const l of face.loops)for(const co of l.coedges){const ed=N.edges.get(co.edge),c=ed.curve;console.log('edge',ed.id,'trim',c.t0,c.t1,'start',c.basis.start&&c.basis.start.p,'end',c.basis.end&&c.basis.end.p);
  const S=c.basis.surfaces.find(s=>s.type==='bspline');for(const q of c.basis.chart){const f=L.foot(S,q);console.log('   chart',q.map(x=>x.toFixed(7)).join(','),'on',S.node,'u',f.u.toFixed(6),'v',f.v.toFixed(6));}}
