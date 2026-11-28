// Part B, offset surface 6329 (face 6288) over B-surface 6328: which extension of the basis past its
// knot range puts the SP_CURVEs on their vertices and on the edges' other fins?
// For every SP_CURVE fin on this offset: the vertices' distance to the curve's ends, and the distance
// from the curve's image to the other fin's image (independent geometry), under each extension:
//   conv    the converter's (tangent extension with the twist term, src/geom/eval.js)
//   notw    tangent extension without the twist term (normal of the edge kept)
//   poly    the end knot span's polynomial carried on (no extension at all, just extrapolated)
//   c2      second-order Taylor of that polynomial at the edge (curvature-continuous)
//   clamp   no extension: v held at the edge
//   flip    conv with the offset on the other side (a misread sense)
// Control: inside the knot range all variants agree, and the fins must agree there to ~edge tolerance.
const R='/home/user/solidworks-converters';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2015/0739c559_[HEAD-COVR-MIL1-COMN-00] Facemask & Mouthguard (Master).SLDPRT';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const OFF=+(process.argv[2]||6329);
const off=[...M.faces].map(f=>f.surface).find(s=>s.node===OFF);const bas=off.basis,dsgn=bas.sense===-1?-off.d:off.d;
const nu=bas.ctrl.length,nv=bas.ctrl[0].length,[[u0,u1],[v0,v1]]=G.surfaceRange(bas);
console.log('offset',OFF,'d',off.d,'along natural normal by',dsgn,'basis',bas.node,'v range',v0,v1,'u range',u0,u1);
// basis evaluation on a fixed knot span (extrapolates the span's polynomial), with first derivatives
function spanEval(u,v,ku,kv){const bu=G.basis(bas.ku,bas.du,ku,u),bv=G.basis(bas.kv,bas.dv,kv,v);let A=[0,0,0],Au=[0,0,0],Av=[0,0,0],W=0,Wu=0,Wv=0;
  for(let a=0;a<=bas.du;a++)for(let b=0;b<=bas.dv;b++){const i=ku-bas.du+a,j=kv-bas.dv+b,w=bas.weights?bas.weights[i][j]:1,q=bas.ctrl[i][j];
    const f=bu.B[a]*bv.B[b]*w,fu=bu.D[a]*bv.B[b]*w,fv=bu.B[a]*bv.D[b]*w;A=G.add(A,G.mul(q,f));Au=G.add(Au,G.mul(q,fu));Av=G.add(Av,G.mul(q,fv));W+=f;Wu+=fu;Wv+=fv;}
  const p=G.mul(A,1/W);return {p,du:G.mul(G.sub(Au,G.mul(p,Wu)),1/W),dv:G.mul(G.sub(Av,G.mul(p,Wv)),1/W)};}
const spanOf=(K,p,n,t)=>G.span(K,p,n,Math.min(K[n],Math.max(K[p],t)));
const poly=(u,v)=>spanEval(u,v,spanOf(bas.ku,bas.du,nu,u),spanOf(bas.kv,bas.dv,nv,v));
// second-order Taylor in v (and u) at the clamped point, of the span polynomial
function taylor2(u,v){const uc=Math.min(u1,Math.max(u0,u)),vc=Math.min(v1,Math.max(v0,v));if(uc===u&&vc===v)return poly(u,v);
  const h=1e-4*(v1-v0),g=1e-4*(u1-u0),ku=spanOf(bas.ku,bas.du,nu,uc),kv=spanOf(bas.kv,bas.dv,nv,vc);
  const P=(x,y)=>spanEval(x,y,ku,kv).p,a=u-uc,b=v-vc;
  const S0=P(uc,vc),Su=G.mul(G.sub(P(uc+g,vc),P(uc-g,vc)),1/(2*g)),Sv=G.mul(G.sub(P(uc,vc+h),P(uc,vc-h)),1/(2*h));
  const Suu=G.mul(G.add(G.sub(P(uc+g,vc),G.mul(S0,2)),P(uc-g,vc)),1/(g*g)),Svv=G.mul(G.add(G.sub(P(uc,vc+h),G.mul(S0,2)),P(uc,vc-h)),1/(h*h));
  const Suv=G.mul(G.sub(G.sub(P(uc+g,vc+h),P(uc+g,vc-h)),G.sub(P(uc-g,vc+h),P(uc-g,vc-h))),1/(4*g*h));
  const p=G.add(S0,G.add(G.add(G.mul(Su,a),G.mul(Sv,b)),G.add(G.add(G.mul(Suu,a*a/2),G.mul(Svv,b*b/2)),G.mul(Suv,a*b))));
  return {p,du:G.add(Su,G.add(G.mul(Suu,a),G.mul(Suv,b))),dv:G.add(Sv,G.add(G.mul(Svv,b),G.mul(Suv,a)))};}
function notwist(u,v){const uc=Math.min(u1,Math.max(u0,u)),vc=Math.min(v1,Math.max(v0,v));const e=G.bsplineSurface(bas,uc,vc);
  return {p:G.add(e.p,G.add(G.mul(e.du,u-uc),G.mul(e.dv,v-vc))),du:e.du,dv:e.dv};}
function clamp(u,v){return G.bsplineSurface(bas,Math.min(u1,Math.max(u0,u)),Math.min(v1,Math.max(v0,v)));}
const offPt=(ev,sg)=>(u,v)=>{const e=ev(u,v);return G.add(e.p,G.mul(G.unit(G.cross(e.du,e.dv)),sg*dsgn));};
const V={conv:(u,v)=>G.surfaceEval(off,u,v).p,notw:offPt(notwist,1),poly:offPt(poly,1),c2:offPt(taylor2,1),clamp:offPt(clamp,1),
  flip:(u,v)=>{const e=G.surfaceEval(bas,u,v);return G.add(e.p,G.mul(G.unit(G.cross(e.du,e.dv)),-dsgn));}};
// control on the variants: inside the range they agree
{let mx=0;for(let i=0;i<=20;i++)for(let j=0;j<=20;j++){const u=u0+(u1-u0)*i/20,v=v0+(v1-v0)*j/20,a=V.conv(u,v);for(const k of ['notw','poly','c2','clamp'])mx=Math.max(mx,G.dist(a,V[k](u,v)));}
  console.log('control: variants inside the knot range agree to',mx.toExponential(2));}
// all fins on this offset
const nearestOnImage=(f,lo,hi,q)=>{let bt=lo,bd=Infinity;for(let k=0;k<=600;k++){const t=lo+(hi-lo)*k/600,d=G.dist(f(t),q);if(d<bd){bd=d;bt=t;}}
  let h=(hi-lo)/600;for(let k=0;k<70;k++){for(const x of [bt-h,bt+h]){if(x<lo||x>hi)continue;const d=G.dist(f(x),q);if(d<bd){bd=d;bt=x;}}h/=2;}return {t:bt,d:bd};};
for(const e of M.edges.values()){
  const mine=e.pcurves.find(pc=>{const k=pc.curve.type==='trimmed'?pc.curve.basis:pc.curve;return k.type==='spcurve'&&k.surface===off;});if(!mine)continue;
  const c=mine.curve.type==='trimmed'?mine.curve.basis:mine.curve,[ta,tb]=G.curveRange(c),uvA=G.curvePoint(c.c2,ta),uvB=G.curvePoint(c.c2,tb);
  const vmin=Math.min(...Array.from({length:101},(_,i)=>G.curvePoint(c.c2,ta+(tb-ta)*i/100)[1])),vmax=Math.max(...Array.from({length:101},(_,i)=>G.curvePoint(c.c2,ta+(tb-ta)*i/100)[1]));
  const otherPc=e.pcurves.find(pc=>pc!==mine),oc=otherPc?(otherPc.curve.type==='trimmed'?otherPc.curve.basis:otherPc.curve):(e.tolerant?null:e.curve);
  console.log('\nedge',e.id,'tolerant',e.tolerant,'tol',e.tolerance,'v',e.v,'vtol',e.v&&e.v.map(v=>M.vertices.get(v).tolerance),'2D uv',uvA.slice(0,2).map(x=>x.toFixed(7)),'->',uvB.slice(0,2).map(x=>x.toFixed(7)),'v span',vmin.toFixed(7),vmax.toFixed(7),'past range by',Math.max(0,v0-vmin).toExponential(3),Math.max(0,vmax-v1).toExponential(3),
    'other',oc?(oc.type+(oc.surface?' on '+oc.surface.type:'')):'none');
  const img=k=>t=>{const q=G.curvePoint(c.c2,t);return V[k](q[0],q[1]);};
  for(const k of Object.keys(V)){const f=img(k);let line=k.padEnd(6);
    if(e.v)for(const v of e.v){const p=M.vertices.get(v).p;line+=' v'+v+': end '+Math.min(G.dist(f(ta),p),G.dist(f(tb),p)).toExponential(2)+' foot '+nearestOnImage(f,ta,tb,p).d.toExponential(2);}
    if(oc){const [oa,ob]=G.curveRange(oc),og=t=>G.curvePoint(oc,t);let inside=0,outside=0,worstT=null;
      for(let i=0;i<=200;i++){const t=ta+(tb-ta)*i/200,q=G.curvePoint(c.c2,t),d=nearestOnImage(og,oa,ob,f(t)).d,isIn=q[1]>=v0&&q[1]<=v1;if(isIn)inside=Math.max(inside,d);else if(d>outside){outside=d;worstT=t;}}
      line+=' | to other fin: in range max '+inside.toExponential(2)+', past range max '+outside.toExponential(2);}
    console.log(line);}
}
