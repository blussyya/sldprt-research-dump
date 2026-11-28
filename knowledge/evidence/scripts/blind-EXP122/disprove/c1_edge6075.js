// Part B, edge 6075: the edge, its curve and fins, the surface under the SP_CURVE, how far the
// 2D curve runs past the basis's knot range, the basis curvature there, and the converter's fit.
// node c1_edge6075.js [edge id]
const R='/home/user/solidworks-converters';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2015/0739c559_[HEAD-COVR-MIL1-COMN-00] Facemask & Mouthguard (Master).SLDPRT';
const B=S.readBrep(fs.readFileSync(file)),M=N.build(B.parsed);
const ID=+(process.argv[2]||6075),e=M.edges.get(ID),V=id=>M.vertices.get(id);
const desc=s=>s?{type:s.type,node:s.node,sense:s.sense,...(s.type==='offset'?{d:s.d,basis:desc(s.basis)}:{}),
  ...(s.type==='bspline'?{du:s.du,dv:s.dv,nu:s.ctrl.length,nv:s.ctrl[0].length,urange:[s.ku[s.du],s.ku[s.ctrl.length]],vrange:[s.kv[s.dv],s.kv[s.ctrl[0].length]],rational:!!s.weights,uP:s.uPeriodic,vP:s.vPeriodic,uC:s.uClosed,vC:s.vClosed}:{})}:null;
console.log('edge',ID,'v',e.v,'sameSense',e.sameSense,'tol',e.tolerance,'tolerant',e.tolerant);
const show=(k,lab)=>{const c=k.type==='trimmed'?k.basis:k;console.log(lab,k.type,k.type==='trimmed'?{t0:k.t0,t1:k.t1,basisSense:k.basisSense}:'',c.type,
  c.type==='spcurve'?JSON.stringify({c2deg:c.c2.degree,n:c.c2.ctrl.length,range:G.curveRange(c),rational:!!c.c2.weights,surface:desc(c.surface)}):'');return c;};
const c=show(e.curve,'edge curve');
const fins=e.pcurves.map((pc,i)=>({...pc,c:show(pc.curve,'fin '+i+' face '+pc.face+' sameSense '+pc.sameSense)}));
const facesOf=M.faces.filter(f=>f.loops.some(l=>l.coedges.some(co=>co.edge===ID)));
for(const f of facesOf)console.log('face',f.id,'surface',JSON.stringify(desc(f.surface)),'sameSense',f.sameSense,'is SP_CURVE surface?',f.surface===c.surface);
for(const v of e.v)console.log('vertex',v,V(v).p,'tol',V(v).tolerance);
// raw knot data of the basis, straight from the parsed nodes, to check the reader's knot vector
const off=c.surface,bas=off.basis||off;
const nodeById=new Map(B.parsed.nodes.map(n=>[n.index,n]));
const bsNode=B.parsed.nodes.find(n=>n.name==='B_SURFACE'&&n.values.node_id===bas.node);
if(bsNode){const nu=nodeById.get(bsNode.values.nurbs).values;console.log('basis NURBS raw: u_knots',nodeById.get(nu.u_knots).values.knots,'mult',nodeById.get(nu.u_knot_mult).values.mult,
  '\n v_knots',nodeById.get(nu.v_knots).values.knots,'mult',nodeById.get(nu.v_knot_mult).values.mult,'\n degrees',nu.u_degree,nu.v_degree,'n',nu.n_u_vertices,nu.n_v_vertices,'rational',nu.rational,'periodic',nu.u_periodic,nu.v_periodic,'closed',nu.u_closed,nu.v_closed,'form',nu.form||'',Object.keys(nu).join(','));}
const offNode=B.parsed.nodes.find(n=>n.name==='OFFSET_SURF'&&n.values.node_id===off.node);
if(offNode)console.log('OFFSET_SURF raw values',JSON.stringify(offNode.values));
if(bsNode)console.log('B_SURFACE raw values',JSON.stringify(bsNode.values));
// where the 2D curve is relative to the basis range
const [ta,tb]=G.curveRange(c),[[u0,u1],[v0,v1]]=G.surfaceRange(bas);
let firstOut=null,lastOut=null,maxOut={u:0,v:0};
for(let i=0;i<=4000;i++){const t=ta+(tb-ta)*i/4000,q=G.curvePoint(c.c2,t),ou=Math.max(u0-q[0],q[0]-u1,0),ov=Math.max(v0-q[1],q[1]-v1,0);
  if(ou>0||ov>0){if(firstOut===null)firstOut=t;lastOut=t;}maxOut.u=Math.max(maxOut.u,ou);maxOut.v=Math.max(maxOut.v,ov);}
console.log('2D curve range',ta,tb,'start uv',G.curvePoint(c.c2,ta).slice(0,2),'end uv',G.curvePoint(c.c2,tb).slice(0,2));
console.log('basis range u',u0,u1,'v',v0,v1,'; 2D curve outside the range for t in',firstOut,lastOut,'max past: u',maxOut.u,'v',maxOut.v);
if(e.curve.type==='trimmed'){for(const t of [e.curve.t0,e.curve.t1]){const q=G.curvePoint(c.c2,t);console.log('trim end t',t,'uv',q.slice(0,2));}}
// projections of each vertex
for(const v of e.v){const r=G.curveProject(c,V(v).p);const q=G.curvePoint(c.c2,r.t);console.log('vertex',v,'curveProject t',r.t,'d',r.d.toExponential(3),'uv',q.slice(0,2));}
// basis curvature across u and along v where the curve leaves the range (the edge point at v = v1 or v0)
function curv(s,u,v){const h=1e-6,e0=G.surfaceEval(s,u,v),n=G.unit(G.cross(e0.du,e0.dv)),
  Suu=G.mul(G.sub(G.surfaceEval(s,u+h,v).du,G.surfaceEval(s,u-h,v).du),1/(2*h)),Svv=G.mul(G.sub(G.surfaceEval(s,u,v+h).dv,G.surfaceEval(s,u,v-h).dv),1/(2*h)),
  Suv=G.mul(G.sub(G.surfaceEval(s,u+h,v).dv,G.surfaceEval(s,u-h,v).dv),1/(2*h));
  const E=G.dot(e0.du,e0.du),Fm=G.dot(e0.du,e0.dv),Gm=G.dot(e0.dv,e0.dv),L=G.dot(Suu,n),Mm=G.dot(Suv,n),Nn=G.dot(Svv,n);
  const H=(E*Nn-2*Fm*Mm+Gm*L)/(2*(E*Gm-Fm*Fm)),K=(L*Nn-Mm*Mm)/(E*Gm-Fm*Fm),disc=Math.sqrt(Math.max(0,H*H-K));
  return {ku:L/E,kv:Nn/Gm,k1:H+disc,k2:H-disc};}
const offSign=bas.sense===-1?-off.d:off.d;
console.log('offset d',off.d,'basis sense',bas.sense,'offset along natural normal by',offSign);
for(const t of [ta+(tb-ta)*0.5,firstOut,lastOut,tb].filter(x=>x!==null)){const q=G.curvePoint(c.c2,t),uc=Math.min(u1,Math.max(u0,q[0])),vc=Math.min(v1,Math.max(v0,q[1])),k=curv(bas,uc,vc);
  console.log(' t',t.toFixed(6),'at clamped uv',uc.toFixed(6),vc.toFixed(6),'kappa_u',k.ku.toFixed(2),'(radius',(1/k.ku*1e3).toFixed(3),'mm) kappa_v',k.kv.toFixed(2),'principal',k.k1.toFixed(2),k.k2.toFixed(2),'1 - d*kappa_u',(1-offSign*k.ku).toFixed(4),'1 - d*k1',(1-offSign*k.k1).toFixed(4),'1 - d*k2',(1-offSign*k.k2).toFixed(4));}
// the converter's fit
const vtol=e.v.map(v=>V(v).tolerance||0);
try{const r=F.edgeCurve(e,c,V(e.v[0]).p,V(e.v[1]).p,{tolerance:1e-8,vertexTolerance:vtol});
  console.log('fit error',r.error.toExponential(3),'t0',r.t0,'t1',r.t1);}catch(err){console.log('fit threw',err.message);}
// the SP_CURVE's ends against the vertices
for(const t of [ta,tb])for(const v of e.v)console.log('C(',t,') to vertex',v,G.dist(G.curvePoint(c,t),V(v).p).toExponential(3));
// the fins' curves against the vertices
for(const fn of fins){const [a,b]=G.curveRange(fn.c);for(const t of [a,b])for(const v of e.v){let d;try{d=G.dist(G.curvePoint(fn.c,t),V(v).p).toExponential(3);}catch(err){d=err.message;}console.log(' fin face',fn.face,'C(',t,') to vertex',v,d);}}
