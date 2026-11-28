/* My own evaluator for rolling-ball blends, written for this check. It does not use fit.js.
 * It uses only the converter's evaluation of the base surfaces (G.surfaceEval / G.surfaceInverse on
 * planes, cylinders, B-surfaces, offsets...).
 *
 * A constant-radius rolling-ball blend is the envelope of a ball of radius r whose centre runs along
 * the spine. Parasolid stores the spine as the intersection of two offset surfaces. So for a point X:
 *   spinePoint(B, X)  the spine point c with (X - c) normal to the spine's tangent (Newton in the plane
 *                     through X normal to the tangent, repeated until the tangent stops changing)
 *   foot(S, X)        signed distance and normal; for a blend it is |X - c| - r (a pipe), for a
 *                     zero-radius blend |X - c| (a curve)
 *   section(B, c)     the two contacts P1 (support 0), P2 (support 1) of the ball centred at c
 *   frac(B, X)        the angle from P1 to X over the angle from P1 to P2, in the section through X
 *   arcLength(B, X, Y) length of the spine between the sections through X and Y (chord sums at h and
 *                     h/2, Richardson), with an error estimate
 */
module.exports=function(G){
const {add,sub,mul,dot,cross,norm,unit,dist}=G;
const near=new Map();          // warm starts for B-surface feet, per surface object
const seeds=new Map();         // last spine point per blend
let footFails=0,deadline=Infinity;   // a per-call time limit set by the caller (setDeadline)
function radius(B){const a=Math.abs(B.range[0]),b=Math.abs(B.range[1]);if(Math.abs(a-b)>1e-12)throw Error('variable blend '+B.node);return a;}
function foot(S,X){
  if(Date.now()>deadline)throw Error('deadline');
  if(S.type==='blend'){const r=radius(S),c=spinePoint(S,X),v=sub(X,c.p),rho=norm(v),n=mul(v,1/rho);
    return {q:add(c.p,mul(n,r)),n,d:rho-r};}
  const r=G.surfaceInverse(S,X,near.get(S)),e=G.surfaceEval(S,r.u,r.v),n=unit(cross(e.du,e.dv)),d=dot(sub(X,e.p),n);
  near.set(S,{u:r.u,v:r.v});
  const off=norm(sub(sub(X,e.p),mul(n,d)));
  if(off>1e-9){   // warm start landed on a wrong foot: search afresh
    const r2=G.surfaceInverse(S,X,null),e2=G.surfaceEval(S,r2.u,r2.v),n2=unit(cross(e2.du,e2.dv)),d2=dot(sub(X,e2.p),n2),off2=norm(sub(sub(X,e2.p),mul(n2,d2)));
    near.set(S,{u:r2.u,v:r2.v});if(off2>1e-9)footFails++;
    return {q:e2.p,n:n2,d:d2,off:off2};}
  return {q:e.p,n,d,off};
}
/* Point on S1 ∩ S2 in the plane (Y - g)·T = 0, Newton from Y0. */
function planeSolve(S1,S2,g,T,Y0){
  let Y=Y0;
  for(let it=0;it<60;it++){
    const a=foot(S1,Y),b=foot(S2,Y),F=[a.d,b.d,dot(sub(Y,g),T)];
    const det=dot(a.n,cross(b.n,T));if(Math.abs(det)<1e-12)throw Error('planeSolve: tangent surfaces');
    const c0=cross(b.n,T),c1=cross(T,a.n),c2=cross(a.n,b.n);
    const D=mul(add(add(mul(c0,F[0]),mul(c1,F[1])),mul(c2,F[2])),-1/det);
    Y=add(Y,D);if(norm(D)<1e-14)break;   // Newton: the error after a 1e-14 m step is far below it
  }
  return Y;
}
function tangentAt(S1,S2,Y){return unit(cross(foot(S1,Y).n,foot(S2,Y).n));}
function spineCurve(B){let c=B.spine;if(c.type==='trimmed')c=c.basis;return c;}
function chartProject(chart,X){let best=null;
  for(let i=0;i+1<chart.length;i++){const a=chart[i],d=sub(chart[i+1],a),L2=dot(d,d)||1,t=Math.max(0,Math.min(1,dot(sub(X,a),d)/L2)),q=add(a,mul(d,t)),dd=dist(q,X);
    if(!best||dd<best.d)best={q,d:dd,T:unit(d)};}
  return best;}
/* A stand-in for a blend's spine: a B-spline curve the caller has checked against the exact spine
 * (spinePoint with the stand-in off). Nearest point by sampling 4 per control point, then Gauss-Newton. */
const curveFor=new Map();
function useSpineCurve(B,c){if(c)curveFor.set(B,c);else curveFor.delete(B);}
function nearestOnCurve(c,X){const [a,b]=G.curveRange(c),n=Math.max(64,c.ctrl.length*4);let bt=a,bd=Infinity;
  for(let i=0;i<=n;i++){const t=a+(b-a)*i/n,d=dist(G.bsplineCurve(c,t).p,X);if(d<bd){bd=d;bt=t;}}
  let t=bt;for(let it=0;it<100;it++){const e=G.bsplineCurve(c,t),dd=dot(e.d,e.d);const nt=Math.min(b,Math.max(a,t+dot(sub(X,e.p),e.d)/dd));if(Math.abs(nt-t)<1e-16*(1+Math.abs(t))){t=nt;break;}t=nt;}
  const e=G.bsplineCurve(c,t);return {p:e.p,T:unit(e.d),t};}
function spinePoint(B,X){
  if(curveFor.has(B))return nearestOnCurve(curveFor.get(B),X);
  const sp=spineCurve(B);
  if(sp.type!=='intersection'){const r=G.curveProject(sp,X);return {p:G.curvePoint(sp,r.t),T:unit(G.curveTangent(sp,r.t)),t:r.t};}
  const [S1,S2]=sp.surfaces;
  let c,T;const s=seeds.get(B);
  if(s&&dist(s.p,X)<4*radius(B)+1e-3){c=s.p;T=s.T;}else{const q=chartProject(sp.chart,X);c=q.q;T=q.T;}
  // Solve g = (X - c)·T(c) = 0 along the spine. The step delta moves to the plane through c + delta T
  // normal to T. delta = g is the plain fixed point (linear, ratio about r x spine curvature); after the
  // first step the slope of g against delta is estimated from the last two steps (secant).
  c=planeSolve(S1,S2,X,T,c);T=tangentAt(S1,S2,c);
  let g=dot(sub(X,c),T),slope=-1;
  for(let it=0;it<80;it++){
    let delta=-g/slope;if(!isFinite(delta))delta=g;
    const g0=add(c,mul(T,delta)),c2=planeSolve(S1,S2,g0,T,g0);let T2=tangentAt(S1,S2,c2);if(dot(T2,T)<0)T2=mul(T2,-1);
    const g2=dot(sub(X,c2),T2),moved=dot(sub(c2,c),T);
    if(Math.abs(moved)>1e-15){const m=(g2-g)/moved;if(m<-0.05&&m>-20)slope=m;}
    c=c2;T=T2;g=g2;if(Math.abs(moved)<1e-14&&Math.abs(g)<1e-13)break;
  }
  seeds.set(B,{p:c,T});
  return {p:c,T};
}
function contact(B,i,c){
  const S=B.surfaces[i];
  if(S.type==='blend'&&Math.abs(S.range[0])<1e-12&&Math.abs(S.range[1])<1e-12)return spinePoint(S,c).p;  // a zero-radius blend: a curve
  return foot(S,c).q;
}
function section(B,c){return {P1:contact(B,0,c),P2:contact(B,1,c)};}
/* Where X sits on blend B: pipe residual, the section, and the angle fraction from support 0. */
function frac(B,X){
  const r=radius(B),c=spinePoint(B,X),{P1,P2}=section(B,c.p);
  const a1=sub(P1,c.p),a2=sub(P2,c.p),x=sub(X,c.p),ax=unit(cross(a1,a2));
  const tot=Math.atan2(dot(cross(a1,a2),ax),dot(a1,a2)),th=Math.atan2(dot(cross(a1,x),ax),dot(a1,x));
  return {f:th/tot,tot,r,pipe:norm(x)-r,c:c.p,T:c.T,P1,P2,inPlane:dot(x,c.T),
    contactR:[norm(a1)-r,norm(a2)-r],dP1:dist(X,P1),dP2:dist(X,P2)};
}
function marchLen(S1,S2,A,Bp,TA,h){
  let Y=A,T=TA,s=0;
  for(let k=0;k<2000000;k++){
    if(dot(sub(Bp,Y),T)<=h*1.000001){s+=dist(Y,Bp);return s;}
    const Y2=planeSolve(S1,S2,add(Y,mul(T,h)),T,add(Y,mul(T,h)));let T2=tangentAt(S1,S2,Y2);if(dot(T2,T)<0)T2=mul(T2,-1);
    s+=dist(Y,Y2);Y=Y2;T=T2;
  }
  throw Error('marchLen: no end');
}
/* Spine length between the sections through X and Y; positive when Y is ahead along +tangent at X. */
function arcLength(B,X,Y,h){
  const sp=spineCurve(B),a=spinePoint(B,X),b=spinePoint(B,Y);
  if(sp.type!=='intersection'){   // exact curve: Gauss-Legendre on |C'(t)|
    const g=[[-0.9061798459386640,0.2369268850561891],[-0.5384693101056831,0.4786286704993665],[0,0.5688888888888889],[0.5384693101056831,0.4786286704993665],[0.9061798459386640,0.2369268850561891]];
    const n=256,t0=a.t,t1=b.t;let L=0;for(let k=0;k<n;k++){const x0=t0+(t1-t0)*k/n,x1=t0+(t1-t0)*(k+1)/n;for(const [z,w] of g)L+=w*(x1-x0)/2*norm(G.curveTangent(sp,(x0+x1)/2+(x1-x0)/2*z));}
    return {s:L,err:0,sign:Math.sign(t1-t0)};}
  const [S1,S2]=sp.surfaces;let T=a.T;const sign=dot(sub(b.p,a.p),T)>=0?1:-1;if(sign<0)T=mul(T,-1);
  const L1=marchLen(S1,S2,a.p,b.p,T,h),L2=marchLen(S1,S2,a.p,b.p,T,h/2);
  return {s:sign*(4*L2-L1)/3,err:Math.abs(L2-L1)/3,sign};
}
return {foot,planeSolve,spinePoint,section,frac,arcLength,marchLen,spineCurve,radius,setDeadline:ms=>{deadline=ms;},useSpineCurve,stats:()=>({footFails})};
};
