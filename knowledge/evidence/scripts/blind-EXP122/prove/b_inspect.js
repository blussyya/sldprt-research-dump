// Part B edge 6075: the native model's data, and main's fit of it.
const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2015/0739c559_[HEAD-COVR-MIL1-COMN-00] Facemask & Mouthguard (Master).SLDPRT';
let t=Date.now();const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);console.log('load ms',Date.now()-t,'faces',M.faces.length,'edges',M.edges.size);
const e=M.edges.get(6075),c=e.curve,b=c.basis;
console.log('edge',e.id,'v',e.v,'sameSense',e.sameSense,'edge tol',e.tolerance,'curve',c.type,'basisSense',c.basisSense,'trim',c.t0,c.t1);
console.log('stored point_1',c.p0,'point_2',c.p1);
const s=b.surface;console.log('surface',s.type,'node',s.node,'sense',s.sense,'offset d',s.d,'basis',s.basis.type,'node',s.basis.node,'basis sense',s.basis.sense);
const q=s.basis;console.log('basis du dv',q.du,q.dv,'nu nv',q.ctrl.length,q.ctrl[0].length,'rational',!!q.weights,'u range',q.ku[q.du],q.ku[q.ctrl.length],'v range',q.kv[q.dv],q.kv[q.ctrl[0].length],'periodic/closed',q.uPeriodic,q.vPeriodic,q.uClosed,q.vClosed);
console.log('ku',JSON.stringify(q.ku));console.log('kv',JSON.stringify(q.kv));
console.log('c2 degree',b.c2.degree,'nctrl',b.c2.ctrl.length,'range',G.curveRange(b),'knots',JSON.stringify(b.c2.knots));
// (u,v) along the trim
const lo=Math.min(c.t0,c.t1),hi=Math.max(c.t0,c.t1);
for(let i=0;i<=20;i++){const tt=lo+(hi-lo)*i/20,uv=G.bsplineCurve(b.c2,tt).p;console.log('  t',tt.toFixed(6),'u',uv[0].toFixed(6),'v',uv[1].toFixed(6));}
for(const id of e.v){const v=M.vertices.get(id);console.log('vertex',id,v.p,'tol',v.tolerance);}
for(const pc of e.pcurves){const k=pc.curve.type==='trimmed'?pc.curve.basis:pc.curve;console.log('fin face',pc.face,'curve',pc.curve.type,pc.curve.type==='trimmed'?[pc.curve.t0,pc.curve.t1]:'','basis',k.type,k.surface?k.surface.type+(k.surface.type==='offset'?':'+k.surface.basis.type:''):'','same object as edge curve',pc.curve===c);}
// faces on the edge
for(const f of M.faces)for(const l of f.loops)for(const co of l.coedges)if(co.edge===6075)console.log('face',f.id,'surface',f.surface.type,f.surface.node,f.surface.type==='offset'?'basis '+f.surface.basis.type+' '+f.surface.basis.node+' d '+f.surface.d:'');
const V=e.v.map(id=>M.vertices.get(id));
t=Date.now();const r=F.edgeCurve(e,b,V[0].p,V[1].p,{tolerance:1e-8,vertexTolerance:V.map(v=>v.tolerance)});
console.log('main edgeCurve error',r.error,'t0',r.t0,'t1',r.t1,'ms',Date.now()-t);
for(let i=0;i<2;i++){const pr=G.curveProject(b,V[i].p);console.log('projection end',i,'t',pr.t,'d',pr.d,'uv',G.bsplineCurve(b.c2,pr.t).p.slice(0,2));}
