// Part A edge 152: what the native model holds (curve, trim, vertices, fins).
const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2025/f0b9a118_Standoff_M3x0.5_37 mm_Male to Female.SLDPRT';
const t0=Date.now();
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
console.log('load ms',Date.now()-t0,'faces',M.faces.length,'edges',M.edges.size);
const e=M.edges.get(152);
const c=e.curve;
console.log('edge',e.id,'v',e.v,'sameSense',e.sameSense,'tol',e.tolerance,'curve type',c.type);
if(c.type==='trimmed'){console.log('basisSense',c.basisSense,'t0',c.t0,'t1',c.t1,'p0',c.p0,'p1',c.p1);
  const b=c.basis;console.log('basis',b.type,'surface',b.surface.type,b.surface.node,'c2 deg',b.c2.degree,'nctrl',b.c2.ctrl.length,'range',G.curveRange(b),'sptol',b.tolerance);
  if(b.surface.type==='bspline')console.log('surf du dv',b.surface.du,b.surface.dv,'n',b.surface.ctrl.length,b.surface.ctrl[0].length,'ku range',b.surface.ku[b.surface.du],b.surface.ku[b.surface.ctrl.length],'kv',b.surface.kv[b.surface.dv],b.surface.kv[b.surface.ctrl[0].length]);
  else console.log('surface',JSON.stringify(b.surface,(k,v)=>k==='curve'?'[curve]':v).slice(0,400));
}
for(const id of e.v){const v=M.vertices.get(id);console.log('vertex',id,v.p,'tol',v.tolerance);}
for(const pc of e.pcurves){console.log('fin face',pc.face,'curve',pc.curve.type,pc.curve.type==='trimmed'?[pc.curve.t0,pc.curve.t1,pc.curve.basis.type,pc.curve.basis.surface&&pc.curve.basis.surface.type,'same c2 as edge',pc.curve.basis.c2===c.basis.c2,'same curve obj',pc.curve===c]:'', 'sameSense',pc.sameSense);}
