// Independent reference geometry for the EXP-127 prove check.
// Own rational B-spline surface evaluator, own Newton solvers with finite-difference Jacobians.
// Nothing here calls the converter's evaluator, foot finder, corrector or fitted spine.
'use strict';
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>Math.sqrt(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]),unit=a=>mul(a,1/norm(a)),dist=(a,b)=>norm(sub(a,b));

/* ---- B-spline basis (The NURBS Book A2.1 / A2.3, written out here) ---- */
function findSpan(nc,p,U,u){            // nc = number of control points
  if(u>=U[nc])return nc-1;              // clamp into the last span (end of range)
  if(u<=U[p])return p;
  let lo=p,hi=nc;while(hi-lo>1){const m=(lo+hi)>>1;if(u<U[m])hi=m;else lo=m;}
  return lo;
}
function ders1(i,u,p,U){                // basis values and first derivatives on span i
  const ndu=[[1]],left=[],right=[];
  for(let j=1;j<=p;j++){left[j]=u-U[i+1-j];right[j]=U[i+j]-u;let saved=0;
    for(let r=0;r<j;r++){ndu[j]=ndu[j]||[];ndu[r]=ndu[r]||[];
      const den=right[r+1]+left[j-r];ndu[j][r]=den;const temp=ndu[r][j-1]/den;
      ndu[r][j]=saved+right[r+1]*temp;saved=left[j-r]*temp;}
    ndu[j][j]=saved;}
  const N=[],D=[];for(let j=0;j<=p;j++){N[j]=ndu[j][p];}
  // first derivative: p * (N_{i,p-1}/(U[i+p]-U[i]) - N_{i+1,p-1}/(U[i+p+1]-U[i+1]))
  if(p===0){for(let j=0;j<=p;j++)D[j]=0;return {N,D};}
  for(let r=0;r<=p;r++){let d=0;
    if(r>=1)d+=ndu[r-1][p-1]/ndu[p][r-1];
    if(r<=p-1)d-=ndu[r][p-1]/ndu[p][r];
    D[r]=p*d;}
  return {N,D};
}
/* Rational surface point and first partials. s: {du,dv,ku,kv,ctrl[i][j],weights[i][j]|null}.
 * Parameters outside the knot range are reported in s._out (max excursion), and evaluated by
 * the linear extension S(u0,v0)+(u-u0)Su+(v-v0)Sv (first order) so the caller can see them. */
function surf(s,u,v){
  const nu=s.ctrl.length,nv=s.ctrl[0].length,U=s.ku,V=s.kv;
  const ua=U[s.du],ub=U[nu],va=V[s.dv],vb=V[nv];
  const uc=Math.min(ub,Math.max(ua,u)),vc=Math.min(vb,Math.max(va,v));
  if(uc!==u||vc!==v){s._out=Math.max(s._out||0,Math.abs(u-uc)/(ub-ua),Math.abs(v-vc)/(vb-va));
    const a=u-uc,b=v-vc,e=core(s,uc,vc);
    if(a&&b){s._corner=(s._corner||0)+1;}
    // corner (both out): bilinear, S + Su a + Sv b + Suv a b, unless CORNER=linear
    // the partials of the extension: d/du (S + Su a + Sv b) = Su + Suv b (Sv's change along the edge)
    const su=add(e.su,mul(e.suv,b)),sv=add(e.sv,mul(e.suv,a));
    if(a&&b&&process.env.CORNER!=='linear')return {p:add(e.p,add(add(mul(e.su,a),mul(e.sv,b)),mul(e.suv,a*b))),su,sv};
    return {p:add(e.p,add(mul(e.su,a),mul(e.sv,b))),su,sv};}
  return core(s,u,v);
}
function core(s,u,v){
  const nu=s.ctrl.length,nv=s.ctrl[0].length;
  const iu=findSpan(nu,s.du,s.ku,u),iv=findSpan(nv,s.dv,s.kv,v);
  const bu=ders1(iu,u,s.du,s.ku),bv=ders1(iv,v,s.dv,s.kv);
  let A=[0,0,0],Au=[0,0,0],Av=[0,0,0],Auv=[0,0,0],W=0,Wu=0,Wv=0,Wuv=0;
  for(let a=0;a<=s.du;a++)for(let b=0;b<=s.dv;b++){
    const i=iu-s.du+a,j=iv-s.dv+b,w=s.weights?s.weights[i][j]:1,P=s.ctrl[i][j];
    const n=bu.N[a]*bv.N[b]*w,nU=bu.D[a]*bv.N[b]*w,nV=bu.N[a]*bv.D[b]*w,nUV=bu.D[a]*bv.D[b]*w;
    for(let k=0;k<3;k++){A[k]+=n*P[k];Au[k]+=nU*P[k];Av[k]+=nV*P[k];Auv[k]+=nUV*P[k];}
    W+=n;Wu+=nU;Wv+=nV;Wuv+=nUV;}
  const p=mul(A,1/W),su=mul(sub(Au,mul(p,Wu)),1/W),sv=mul(sub(Av,mul(p,Wv)),1/W);
  // mixed partial of S = A/W: (Auv - Su Wv - Sv Wu - S Wuv)/W
  const suv=mul(sub(sub(sub(Auv,mul(su,Wv)),mul(sv,Wu)),mul(p,Wuv)),1/W);
  return {p,su,sv,suv};
}
function normal(s,u,v){const e=surf(s,u,v);return {p:e.p,n:unit(cross(e.su,e.sv)),su:e.su,sv:e.sv};}
function prange(s){return [[s.ku[s.du],s.ku[s.ctrl.length]],[s.kv[s.dv],s.kv[s.ctrl[0].length]]];}

/* ---- dense linear solve (partial pivoting) ---- */
function solve(A,b){const n=b.length,M=A.map((r,i)=>[...r,b[i]]);
  for(let c=0;c<n;c++){let piv=c;for(let r=c+1;r<n;r++)if(Math.abs(M[r][c])>Math.abs(M[piv][c]))piv=r;
    [M[c],M[piv]]=[M[piv],M[c]];if(!M[c][c])throw Error('singular');
    for(let r=c+1;r<n;r++){const f=M[r][c]/M[c][c];if(!f)continue;for(let k=c;k<=n;k++)M[r][k]-=f*M[c][k];}}
  const x=new Array(n);for(let r=n-1;r>=0;r--){let v=M[r][n];for(let k=r+1;k<n;k++)v-=M[r][k]*x[k];x[r]=v/M[r][r];}
  return x;}
/* Newton with a central-difference Jacobian. F: x -> residual vector (same length). h: per-unknown
 * step. Stops when the step is below stepTol (per unknown, relative to h) or residual is tiny. */
function newton(F,x0,h,opts){opts=opts||{};let x=x0.slice(),r=F(x),rn=Math.hypot(...r);
  for(let it=0;it<(opts.maxIt||60);it++){
    const n=x.length,J=r.map(()=>new Array(n));
    for(let k=0;k<n;k++){const xp=x.slice(),xm=x.slice();xp[k]+=h[k];xm[k]-=h[k];const fp=F(xp),fm=F(xm);
      for(let i=0;i<r.length;i++)J[i][k]=(fp[i]-fm[i])/(2*h[k]);}
    let dx;try{dx=solve(J,r.map(q=>-q));}catch(e){break;}
    // a step under 1e-6 of the difference step (1e-13 of the parameter range) is converged
    const tiny=dx.every((q,i)=>Math.abs(q)<1e-6*h[i]);
    // damped: halve until the residual drops
    let lam=1,xn,rn2,rr;
    for(let k=0;k<12;k++){xn=x.map((q,i)=>q+lam*dx[i]);rr=F(xn);rn2=Math.hypot(...rr);if(rn2<rn||tiny)break;lam/=2;}
    if(!(rn2<=rn)&&!tiny)break;
    if(rn2<=rn){x=xn;r=rr;rn=rn2;}
    if(tiny||rn<1e-18)break;
  }
  return {x,res:rn,r};
}
/* Foot of q on surface s (nearest point), seeded by a grid search or a given (u,v). */
function foot(s,q,seed){
  const [[u0,u1],[v0,v1]]=prange(s);let u,v;
  if(seed){[u,v]=seed;}else{let bd=Infinity;const K=60;
    for(let i=0;i<=K;i++)for(let j=0;j<=K;j++){const uu=u0+(u1-u0)*i/K,vv=v0+(v1-v0)*j/K,d=dist(surf(s,uu,vv).p,q);if(d<bd){bd=d;u=uu;v=vv;}}}
  const hu=(u1-u0)*1e-7,hv=(v1-v0)*1e-7;
  const F=x=>{const e=surf(s,x[0],x[1]),w=sub(q,e.p);return [dot(w,e.su)/norm(e.su),dot(w,e.sv)/norm(e.sv)];};
  const r=newton(F,[u,v],[hu,hv]);const e=normal(s,r.x[0],r.x[1]),w=sub(q,e.p);
  return {u:r.x[0],v:r.x[1],p:e.p,n:e.n,d:dot(w,e.n),side:norm(sub(w,mul(e.n,dot(w,e.n)))),res:r.res};
}
module.exports={add,sub,mul,dot,cross,norm,unit,dist,surf,normal,prange,solve,newton,foot,findSpan,ders1};
