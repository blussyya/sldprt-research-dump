// Part B edge 6075: where the SP_CURVE leaves the basis's v range, what the neighbouring face (a
// cylinder, exact everywhere) says about the edge, the basis's curvature, and where the end lands
// under different extensions of the basis past v0. Own evaluator (homogeneous de Boor with the
// span held fixed, so the first span's polynomial carries on past v0) next to the converter's.
const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2015/0739c559_[HEAD-COVR-MIL1-COMN-00] Facemask & Mouthguard (Master).SLDPRT';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const e=M.edges.get(6075),c=e.curve,b=c.basis,off=b.surface,q=off.basis;
const V=e.v.map(id=>M.vertices.get(id)),P1=V[1].p,P0=V[0].p;
const cyl=M.faces.find(f=>f.id===6272).surface;
const f=x=>x.toExponential(3);
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.hypot(...a),unit=a=>mul(a,1/norm(a)),dist=(a,b)=>norm(sub(a,b));
// own cylinder distance
const cylD=p=>{const w=sub(p,cyl.p),h=dot(w,cyl.a),r=sub(w,mul(cyl.a,h));return norm(r)-cyl.r;};
// own basis functions on a FIXED span k (polynomial of that span, valid for any t)
function bf(U,p,k,t){const Nn=[1],left=[0],right=[0];for(let j=1;j<=p;j++){left[j]=t-U[k+1-j];right[j]=U[k+j]-t;let saved=0;
  for(let r=0;r<j;r++){const temp=Nn[r]/(right[r+1]+left[j-r]);Nn[r]=saved+right[r+1]*temp;saved=left[j-r]*temp;}Nn[j]=saved;}return Nn;}
const spanOf=(U,p,n,t)=>{if(t>=U[n])return n-1-0*(0);let k=p;while(k<n-1&&t>=U[k+1])k++;return k;};
// polynomial-continuation evaluation: span clamped to the first/last nonempty span, t itself not clamped
function evalPoly(s,u,v){const nu=s.ctrl.length,nv=s.ctrl[0].length;
  let ku=spanOf(s.ku,s.du,nu,Math.min(Math.max(u,s.ku[s.du]),s.ku[nu])),kv=spanOf(s.kv,s.dv,nv,Math.min(Math.max(v,s.kv[s.dv]),s.kv[nv]));
  while(kv>s.dv&&s.kv[kv]===s.kv[kv+1])kv--;while(ku>s.du&&s.ku[ku]===s.ku[ku+1])ku--;
  const Bu=bf(s.ku,s.du,ku,u),Bv=bf(s.kv,s.dv,kv,v);let X=[0,0,0],W=0;
  for(let a=0;a<=s.du;a++)for(let bb=0;bb<=s.dv;bb++){const i=ku-s.du+a,j=kv-s.dv+bb,w=(s.weights?s.weights[i][j]:1)*Bu[a]*Bv[bb];X=add(X,mul(s.ctrl[i][j],w));W+=w;}
  return mul(X,1/W);}
const v0=q.kv[q.dv],v1=q.kv[q.ctrl[0].length];
// derivatives by central differences of a point function (steps relative to the ranges)
const hu=1e-5,hv=1e-5*(v1-v0);
const D=(F,u,v)=>{const p=F(u,v),pu=mul(sub(F(u+hu,v),F(u-hu,v)),1/(2*hu)),pv=mul(sub(F(u,v+hv),F(u,v-hv)),1/(2*hv));
  const puu=mul(add(sub(F(u+hu,v),mul(p,2)),F(u-hu,v)),1/(hu*hu)),pvv=mul(add(sub(F(u,v+hv),mul(p,2)),F(u,v-hv)),1/(hv*hv));
  const puv=mul(sub(sub(add(F(u+hu,v+hv),F(u-hu,v-hv)),F(u+hu,v-hv)),F(u-hu,v+hv)),1/(4*hu*hv));return {p,pu,pv,puu,pvv,puv};};
const sgnN=q.sense===-1?-1:1,dOff=q.sense===-1?-off.d:off.d;   // as the converter: offset along the basis's natural normal, sense -1 flips the distance
console.log('offset distance along natural normal',dOff,'(file offset',off.d,', basis sense',q.sense,')');
// 1) curvature of the basis along u and along v at u=0, inside the range, and the side of the centre
console.log('\n1) basis curvature at u=0 (natural normal n = Su x Sv); signed kappa = (S..·n)/|S.|^2, centre on +n side when kappa>0');
for(const v of [v0,v0+0.25*(v1-v0),v0+0.5*(v1-v0),v1]){const vv=Math.min(v1-2*hv,Math.max(v0+2*hv,v)),d=D(evalPoly.bind(null,q),0+2*hu,vv),n=unit(cross(d.pu,d.pv));
  const ku=dot(d.puu,n)/dot(d.pu,d.pu),kv=dot(d.pvv,n)/dot(d.pv,d.pv);
  // principal curvatures from the fundamental forms
  const E=dot(d.pu,d.pu),F_=dot(d.pu,d.pv),Gg=dot(d.pv,d.pv),L=dot(d.puu,n),Mm=dot(d.puv,n),Nn=dot(d.pvv,n),K=(L*Nn-Mm*Mm)/(E*Gg-F_*F_),H=(E*Nn-2*F_*Mm+Gg*L)/(2*(E*Gg-F_*F_)),k1=H+Math.sqrt(Math.max(0,H*H-K)),k2=H-Math.sqrt(Math.max(0,H*H-K));
  console.log(`  v=${vv.toFixed(7)}: radius along u ${f(1/ku)} m, along v ${f(1/kv)} m; principal radii ${f(1/k1)}, ${f(1/k2)}; u-curvature x offset = ${(ku*dOff).toFixed(4)}`);}
// u-line shape: is it a circular arc? radius of the circle through 3 points at u=0,0.5,1
for(const v of [v0,(v0+v1)/2,v1]){const A=evalPoly(q,0,v),B=evalPoly(q,0.5,v),C=evalPoly(q,1,v),a=dist(B,C),bb=dist(A,C),cc=dist(A,B),s=(a+bb+cc)/2,area=Math.sqrt(s*(s-a)*(s-bb)*(s-cc));
  console.log(`  u-line at v=${v.toFixed(7)}: circumradius through u=0,0.5,1 ${f(a*bb*cc/(4*area))} m, chord u0-u1 ${f(bb)} m`);}
// 2) the edge's points: converter's offset (tangent extension past v0) against the cylinder, inside and past the range
console.log('\n2) SP_CURVE points (converter evaluation) to the cylinder of face 6272, edge tolerance',e.tolerance);
const lo=Math.min(c.t0,c.t1),hi=Math.max(c.t0,c.t1);
for(let i=0;i<=16;i++){const t=lo+(hi-lo)*i/16,uv=G.bsplineCurve(b.c2,t).p,X=G.curvePoint(b,t);console.log(`  t ${t.toFixed(5)} v ${uv[1].toFixed(7)} ${uv[1]<v0?'PAST v0 by '+f(v0-uv[1]):'in range  '} cyl distance ${f(Math.abs(cylD(X)))}`);}
// 3) the cylinder fin of the same edge: does it reach the vertices?
const cf=e.pcurves.find(pc=>pc.face===6272).curve;
console.log('\n3) cylinder fin: trim',cf.t0,cf.t1);
for(const [name,t] of [['parm_1',cf.t0],['parm_2',cf.t1]]){const X=G.curvePoint(cf.basis,t);console.log(`  ${name} t=${t}: to v6091 ${f(dist(X,P0))}, to v6150 ${f(dist(X,P1))}, to the cylinder ${f(Math.abs(cylD(X)))}`);}
{const pr=G.curveProject(cf.basis,P1);console.log('  projection of v6150 on the cylinder fin: d',f(pr.d),'t',pr.t);}
console.log('  v6150 to the cylinder',f(Math.abs(cylD(P1))),' v6091 to the cylinder',f(Math.abs(cylD(P0))));
// 4) the end under different extensions of the basis past v0
const uEnd=G.bsplineCurve(b.c2,lo).p[0],vEnd=G.bsplineCurve(b.c2,lo).p[1];
const offsetPt=(F,u,v,d)=>{const x=D(F,u,v);return add(x.p,mul(unit(cross(x.pu,x.pv)),d));};
const tangentExt=(u,v)=>G.surfaceEval(q,u,v).p;   // converter's
const polyExt=(u,v)=>evalPoly(q,u,v);             // the first span's rational polynomial carried on
const taylor2=(u,v)=>{if(v>=v0)return evalPoly(q,u,v);const d=D(evalPoly.bind(null,q),u,v0+2*hv);const b2=v-(v0+2*hv);return add(add(d.p,mul(d.pv,b2)),mul(d.pvv,b2*b2/2));};
console.log(`\n4) end of the edge (t=${lo}, u=${uEnd}, v=${vEnd}, ${f(v0-vEnd)} past v0 = ${((v0-vEnd)/(v1-v0)*100).toFixed(1)}% of the v range)`);
const conv=G.curvePoint(b,lo);
console.log(`  converter offset point: to v6150 ${f(dist(conv,P1))}, to cylinder ${f(Math.abs(cylD(conv)))}`);
for(const [name,F] of [['tangent (converter-like, own diff.)',tangentExt],['polynomial continuation',polyExt],['2nd-order Taylor at v0',taylor2]]){
  const X=offsetPt(F,uEnd+2*hu,vEnd,dOff);   // u nudged inside so central differences stay on one side of u=0
  // closest approach of this extension's SP_CURVE to v6150 near the end
  let best={d:Infinity};for(let i=0;i<=4000;i++){const t=lo+(hi-lo)*0.2*i/4000,uv=G.bsplineCurve(b.c2,t).p,Y=offsetPt(F,Math.max(uv[0],0)+2*hu,uv[1],dOff),dd=dist(Y,P1);if(dd<best.d)best={d:dd,t};}
  console.log(`  ${name}: end to v6150 ${f(dist(X,P1))}, end to cylinder ${f(Math.abs(cylD(X)))}, closest approach to v6150 ${f(best.d)} at t=${best.t.toFixed(6)}; basis point moved ${f(dist(F(uEnd,vEnd),tangentExt(uEnd,vEnd)))} from the tangent one`);}
// control for the differencing: inside the range own offset point vs converter's
{const t=(lo+hi)/2+0.1*(hi-lo),uv=G.bsplineCurve(b.c2,t).p,X=offsetPt(polyExt,uv[0]+2*hu,uv[1],dOff);console.log(`  [control] in range (v=${uv[1].toFixed(7)}): own offset point vs converter ${f(dist(X,G.curvePoint(b,t)))} (u nudge ${2*hu} accounts for some), own to cylinder ${f(Math.abs(cylD(X)))}`);}
// 5) does the spread between extensions grow with the offset distance the way d alone would, or faster near the u radius?
console.log('\n5) end-point spread polynomial vs tangent extension, for other offset distances');
for(const d of [0,0.001,0.002,0.003,0.004,0.0045,dOff,0.005]){const A=offsetPt(tangentExt,uEnd+2*hu,vEnd,d),B=offsetPt(polyExt,uEnd+2*hu,vEnd,d);console.log(`  d=${d.toFixed(4)} spread ${f(dist(A,B))}`);}
