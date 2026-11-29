// Independent reference geometry for the EXP126 prove check. Nothing here calls the converter's
// geometry code: its own B-spline basis and derivatives (The NURBS Book A2.1, A2.3, A3.6, A4.4),
// its own extension past the knot range, its own parametric offsets S + d n, and its own
// Levenberg-Marquardt solver on exact residuals with a numeric Jacobian. The converter is used only
// to read the Parasolid body (readBrep + native.build).
'use strict';
const fs=require('fs');
const PART='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
function load(R){const parsed=require(R+'/src').readBrep(fs.readFileSync(PART)).parsed;return require(R+'/src/brep/native').build(parsed);}

const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>Math.sqrt(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]),unit=a=>mul(a,1/norm(a)),dist=(a,b)=>norm(sub(a,b));

/* ---- B-spline basis ---- */
function findSpan(n,p,t,U){            // n = number of control points - 1
  if(t>=U[n+1]){let k=n;while(k>p&&U[k]===U[k+1])k--;return k;}
  if(t<=U[p])return p;
  let lo=p,hi=n+1;while(hi-lo>1){const m=(lo+hi)>>1;if(t<U[m])hi=m;else lo=m;}return lo;
}
function dersBasis(i,t,p,nd,U){         // A2.3: ders[k][j], k = 0..nd
  const ndu=[...Array(p+1)].map(()=>new Array(p+1).fill(0)),left=new Array(p+1),right=new Array(p+1);ndu[0][0]=1;
  for(let j=1;j<=p;j++){left[j]=t-U[i+1-j];right[j]=U[i+j]-t;let saved=0;
    for(let r=0;r<j;r++){ndu[j][r]=right[r+1]+left[j-r];const temp=ndu[r][j-1]/ndu[j][r];ndu[r][j]=saved+right[r+1]*temp;saved=left[j-r]*temp;}
    ndu[j][j]=saved;}
  const ders=[...Array(nd+1)].map(()=>new Array(p+1).fill(0));for(let j=0;j<=p;j++)ders[0][j]=ndu[j][p];
  const a=[new Array(p+1).fill(0),new Array(p+1).fill(0)];
  for(let r=0;r<=p;r++){let s1=0,s2=1;a[0][0]=1;
    for(let k=1;k<=nd;k++){let d=0;const rk=r-k,pk=p-k;
      if(r>=k){a[s2][0]=a[s1][0]/ndu[pk+1][rk];d=a[s2][0]*ndu[rk][pk];}
      const j1=rk>=-1?1:-rk,j2=(r-1<=pk)?k-1:p-r;
      for(let j=j1;j<=j2;j++){a[s2][j]=(a[s1][j]-a[s1][j-1])/ndu[pk+1][rk+j];d+=a[s2][j]*ndu[rk+j][pk];}
      if(r<=pk){a[s2][k]=-a[s1][k-1]/ndu[pk+1][r];d+=a[s2][k]*ndu[r][pk];}
      ders[k][r]=d;const x=s1;s1=s2;s2=x;}}
  let r=p;for(let k=1;k<=nd;k++){for(let j=0;j<=p;j++)ders[k][j]*=r;r*=(p-k);}
  return ders;
}
/* ---- surface: S and derivatives to order 2 inside the knot range ---- */
function range(s){const nu=s.ctrl.length,nv=s.ctrl[0].length;return [s.ku[s.du],s.ku[nu],s.kv[s.dv],s.kv[nv]];}
function dersIn(s,u,v){
  const nu=s.ctrl.length,nv=s.ctrl[0].length,p=s.du,q=s.dv;
  const iu=findSpan(nu-1,p,u,s.ku),iv=findSpan(nv-1,q,v,s.kv),Nu=dersBasis(iu,u,p,2,s.ku),Nv=dersBasis(iv,v,q,2,s.kv);
  // homogeneous A[k][l] (4-vectors) for k + l <= 2
  const A=[[0,0,0],[0,0],[0]].map(r=>r.map(()=>[0,0,0,0]));
  for(let k=0;k<=2;k++)for(let l=0;l<=2-k;l++){const acc=[0,0,0,0];
    for(let a=0;a<=p;a++)for(let b=0;b<=q;b++){const i=iu-p+a,j=iv-q+b,w=s.weights?s.weights[i][j]:1,P=s.ctrl[i][j],f=Nu[k][a]*Nv[l][b];
      acc[0]+=f*w*P[0];acc[1]+=f*w*P[1];acc[2]+=f*w*P[2];acc[3]+=f*w;}
    A[k][l]=acc;}
  const w=k=>k[3],x=k=>[k[0],k[1],k[2]];
  const W=w(A[0][0]),S=mul(x(A[0][0]),1/W);
  const Su=mul(sub(x(A[1][0]),mul(S,w(A[1][0]))),1/W),Sv=mul(sub(x(A[0][1]),mul(S,w(A[0][1]))),1/W);
  const Suu=mul(sub(sub(x(A[2][0]),mul(Su,2*w(A[1][0]))),mul(S,w(A[2][0]))),1/W);
  const Svv=mul(sub(sub(x(A[0][2]),mul(Sv,2*w(A[0][1]))),mul(S,w(A[0][2]))),1/W);
  const Suv=mul(sub(sub(sub(x(A[1][1]),mul(Sv,w(A[1][0]))),mul(Su,w(A[0][1]))),mul(S,w(A[1][1]))),1/W);
  return {S,Su,Sv,Suu,Suv,Svv};
}
/* Point and first derivatives anywhere. Past an edge (one parameter out) the surface runs on along
 * the edge's cross tangent: S(e) + Su(e) a. Past a corner (both out): model 'bilinear' is
 * S + Su a + Sv b + Suv a b, model 'plane' is S + Su a + Sv b (the corner's tangent plane). */
function ev(s,u,v,model){
  const [u0,u1,v0,v1]=range(s),uc=Math.min(u1,Math.max(u0,u)),vc=Math.min(v1,Math.max(v0,v)),a=u-uc,b=v-vc;
  const D=dersIn(s,uc,vc);
  if(!a&&!b)return {p:D.S,du:D.Su,dv:D.Sv,out:0};
  if(a&&!b)return {p:add(D.S,mul(D.Su,a)),du:D.Su,dv:add(D.Sv,mul(D.Suv,a)),out:1};
  if(b&&!a)return {p:add(D.S,mul(D.Sv,b)),du:add(D.Su,mul(D.Suv,b)),dv:D.Sv,out:1};
  if(model==='plane')return {p:add(D.S,add(mul(D.Su,a),mul(D.Sv,b))),du:D.Su,dv:D.Sv,out:2};
  return {p:add(add(D.S,add(mul(D.Su,a),mul(D.Sv,b))),mul(D.Suv,a*b)),du:add(D.Su,mul(D.Suv,b)),dv:add(D.Sv,mul(D.Suv,a)),out:2};
}
const normalAt=(s,u,v,model)=>{const e=ev(s,u,v,model);return unit(cross(e.du,e.dv));};
/* Parametric offset: S + d n, n the natural normal times sg (+1 or -1). */
function off(s,d,u,v,model){const e=ev(s,u,v,model),n=unit(cross(e.du,e.dv));return {p:add(e.p,mul(n,d)),q:e.p,n,out:e.out};}

/* ---- Levenberg-Marquardt on F(x) = 0, numeric Jacobian, exact residual ---- */
function lm(F,x0,opts){
  opts=opts||{};const h=opts.h||x0.map(()=>1e-7),maxIt=opts.maxIt||200;
  let x=x0.slice(),f=F(x),c=f.reduce((s,y)=>s+y*y,0),mu=1e-6;
  for(let it=0;it<maxIt;it++){
    const n=x.length,m=f.length,J=[];
    for(let k=0;k<n;k++){const xp=x.slice(),xm=x.slice();xp[k]+=h[k];xm[k]-=h[k];const fp=F(xp),fm=F(xm);J.push(fp.map((y,i)=>(y-fm[i])/(2*h[k])));}
    // normal equations (J^T J + mu diag) dx = -J^T f
    const A=[...Array(n)].map((_,i)=>[...Array(n)].map((_,j)=>{let s=0;for(let r=0;r<m;r++)s+=J[i][r]*J[j][r];return s;}));
    const g=[...Array(n)].map((_,i)=>{let s=0;for(let r=0;r<m;r++)s+=J[i][r]*f[r];return s;});
    let improved=false;
    for(let tries=0;tries<30;tries++){
      const M=A.map((row,i)=>row.map((y,j)=>i===j?y*(1+mu)+1e-300:y)),dx=solve(M,g.map(y=>-y));
      if(!dx){mu*=10;continue;}
      const xn=x.map((y,i)=>y+dx[i]),fn=F(xn),cn=fn.reduce((s,y)=>s+y*y,0);
      if(cn<c){x=xn;f=fn;const dc=c-cn;c=cn;mu=Math.max(mu/10,1e-15);improved=true;
        if(dx.every((y,i)=>Math.abs(y)<=1e-15*(1+Math.abs(x[i]))))return {x,f,res:Math.sqrt(c),it};
        break;}
      mu*=10;}
    if(!improved||Math.sqrt(c)<1e-17)return {x,f,res:Math.sqrt(c),it};
  }
  return {x,f,res:Math.sqrt(c),it:maxIt};
}
function solve(M,b){const n=b.length,A=M.map((r,i)=>[...r,b[i]]);
  for(let k=0;k<n;k++){let piv=k;for(let i=k+1;i<n;i++)if(Math.abs(A[i][k])>Math.abs(A[piv][k]))piv=i;
    if(!A[piv][k])return null;[A[k],A[piv]]=[A[piv],A[k]];
    for(let i=k+1;i<n;i++){const f=A[i][k]/A[k][k];for(let j=k;j<=n;j++)A[i][j]-=f*A[k][j];}}
  const x=new Array(n);for(let k=n-1;k>=0;k--){let s=A[k][n];for(let j=k+1;j<n;j++)s-=A[k][j]*x[j];x[k]=s/A[k][k];}return x;}

/* Nearest point of the parametric offset S + d n to X: grid seeds over the range widened by `pad`
 * of its size, then LM on the 3 components of O(u,v) - X. Returns {u,v,d:|O - X|,out}. */
function nearOff(s,d,X,model,opts){
  opts=opts||{};const [u0,u1,v0,v1]=range(s),pad=opts.pad===undefined?0.3:opts.pad,G=opts.grid||40;
  const hu=(u1-u0)*1e-7,hv=(v1-v0)*1e-7;
  let seeds=[];
  if(opts.seed)seeds.push(opts.seed);
  else{for(let i=0;i<=G;i++)for(let j=0;j<=G;j++){const u=u0-pad*(u1-u0)+(1+2*pad)*(u1-u0)*i/G,v=v0-pad*(v1-v0)+(1+2*pad)*(v1-v0)*j/G;
      seeds.push({u,v,d:dist(off(s,d,u,v,model).p,X)});}
    seeds.sort((a,b)=>a.d-b.d);seeds=seeds.slice(0,opts.nSeeds||6);}
  let best=null;
  for(const sd of seeds){const r=lm(x=>sub(off(s,d,x[0],x[1],model).p,X),[sd.u,sd.v],{h:[hu,hv]});
    if(!best||r.res<best.d)best={u:r.x[0],v:r.x[1],d:r.res,out:off(s,d,r.x[0],r.x[1],model).out};}
  return best;
}
module.exports={load,add,sub,mul,dot,cross,norm,unit,dist,findSpan,dersBasis,dersIn,ev,off,normalAt,lm,solve,nearOff,range};

/* ---- B-spline curve (own evaluation): {degree, ctrl, knots, weights|null} ---- */
function curvePt(c,t){
  const n=c.ctrl.length-1,p=c.degree,lo=c.knots[p],hi=c.knots[n+1],tt=Math.min(hi,Math.max(lo,t)),i=findSpan(n,p,tt,c.knots),D=dersBasis(i,tt,p,1,c.knots);
  let P=[0,0,0],Q=[0,0,0],W=0,Wd=0;
  for(let j=0;j<=p;j++){const k=i-p+j,w=c.weights?c.weights[k]:1,X=c.ctrl[k];P=add(P,mul(X,D[0][j]*w));Q=add(Q,mul(X,D[1][j]*w));W+=D[0][j]*w;Wd+=D[1][j]*w;}
  const pt=mul(P,1/W);return {p:pt,d:mul(sub(Q,mul(pt,Wd)),1/W)};
}
function curveRange(c){return [c.knots[c.degree],c.knots[c.ctrl.length]];}
/* Nearest point of a B-spline curve to X: dense samples, then Newton on (C - X).C' with a
 * differenced second derivative, clamped to the range. */
function curveNear(c,X,n,seedT,scan){
  const [a,b]=curveRange(c);let best={t:a,d:Infinity};
  if(seedT!==undefined){best={t:seedT,d:dist(curvePt(c,seedT).p,X)};
    // scan: also try 2 scan + 1 samples within +-scan of the seed (a seed off its point's own station)
    if(scan)for(let k=-40;k<=40;k++){const t=Math.min(b,Math.max(a,seedT+scan*k/40)),d=dist(curvePt(c,t).p,X);if(d<best.d)best={t,d};}}
  else for(let k=0;k<=(n||2000);k++){const t=a+(b-a)*k/(n||2000),d=dist(curvePt(c,t).p,X);if(d<best.d)best={t,d};}
  let t=best.t;
  for(let it=0;it<60;it++){const e=curvePt(c,t),h=(b-a)*1e-7,d2=mul(sub(curvePt(c,Math.min(b,t+h)).d,curvePt(c,Math.max(a,t-h)).d),1/(Math.min(b,t+h)-Math.max(a,t-h)));
    const r=sub(e.p,X),f=dot(r,e.d),fp=dot(e.d,e.d)+dot(r,d2);if(!fp)break;const nt=Math.min(b,Math.max(a,t-f/fp));if(Math.abs(nt-t)<1e-16*(1+Math.abs(t))){t=nt;break;}t=nt;}
  return {t,d:dist(curvePt(c,t).p,X)};
}
/* ---- exact spine of a blend whose spine is the intersection of two parametric offsets ----
 * OA = SA + dA nA, OB = SB + dB nB (dA, dB signed along the natural normals). spinePoint(X, seed)
 * solves OA(uA,vA) = OB(uB,vB) with (OA - X).T = 0, T = nA x nB: the spine point whose normal plane
 * holds X. Returns c, the two feet qA = SA(uA,vA), qB = SB(uB,vB), T, and the residual. */
function twoOffsetSpine(sA,dA,sB,dB,model){
  const [a0,a1,b0,b1]=range(sA),[c0,c1,e0,e1]=range(sB),h=[(a1-a0)*1e-7,(b1-b0)*1e-7,(c1-c0)*1e-7,(e1-e0)*1e-7];
  const parts=x=>{const A=off(sA,dA,x[0],x[1],model),B=off(sB,dB,x[2],x[3],model);return {A,B};};
  function seedFor(X){const A=nearOff(sA,dA,X,model,{pad:1}),B=nearOff(sB,dB,X,model,{pad:1});return [A.u,A.v,B.u,B.v];}
  // seed: null (grid search for the feet of X on both offsets), mode 'feet' (local feet of X on
  // both offsets from these parameters), or mode 'direct' (start the 4-equation solve here). A 'feet'
  // start that ends with a residual over 1e-13 m is retried from the grid: next to a touching (T)
  // limit the offsets' normals are parallel and a continuation can stick at the touching point.
  // 'direct' is not retried; callers read the residual.
  function at(X,seed,mode){
    let x0;
    if(!seed)x0=seedFor(X);
    else if(mode==='direct')x0=seed;
    else{const A=nearOff(sA,dA,X,model,{seed:{u:seed[0],v:seed[1]}}),B=nearOff(sB,dB,X,model,{seed:{u:seed[2],v:seed[3]}});x0=[A.u,A.v,B.u,B.v];}
    const Fn=x=>{const {A,B}=parts(x),T=unit(cross(A.n,B.n));return [...sub(A.p,B.p),dot(sub(A.p,X),T)];};
    let r=lm(Fn,x0,{h,maxIt:100});
    if(seed&&mode!=='direct'&&r.res>1e-13){const r2=lm(Fn,seedFor(X),{h,maxIt:100});if(r2.res<r.res)r=r2;}
    const {A,B}=parts(r.x);
    return {x:r.x,c:mul(add(A.p,B.p),0.5),qA:A.q,qB:B.q,nA:A.n,nB:B.n,T:unit(cross(A.n,B.n)),res:r.res,gap:dist(A.p,B.p),outA:A.out,outB:B.out};
  }
  return {at,seedFor};
}
module.exports.curvePt=curvePt;module.exports.curveRange=curveRange;module.exports.curveNear=curveNear;module.exports.twoOffsetSpine=twoOffsetSpine;

/* Distance from X to the exact contact curve of one side ('A' or 'B') of a two-offset spine S:
 * the contact point P(s) = foot of the spine point s on that support; minimised over the spine
 * station by a scan and a golden-section search along the spine tangent at X's own section. */
function contactCurveDist(S,X,x0,side,opts){
  opts=opts||{};const q0=S.at(X,x0,'direct'),T0=q0.T;
  const P=q=>side==='A'?q.qA:q.qB;
  let last=q0.x;const f=tau=>{const q=S.at(add(X,mul(T0,tau)),last,'direct');last=q.x;return {d:dist(X,P(q)),q};};
  const d0=dist(X,P(q0)),K=40;let L=Math.max(4*d0,opts.min||2e-6);
  let best={tau:0,d:d0,q:q0};
  // widen the scan while its best station is at the scan's edge (a contact curve oblique to the section)
  for(let wide=0;wide<6;wide++){let edge=false;
    for(let k=-K;k<=K;k++){const tau=L*k/K,r=f(tau);if(r.d<best.d){best={tau,d:r.d,q:r.q};edge=Math.abs(k)===K;}}
    if(!edge)break;L*=4;}
  let a=best.tau-L/K,b=best.tau+L/K;const g=0.6180339887498949;
  let x1=b-g*(b-a),x2=a+g*(b-a),f1=f(x1),f2=f(x2);
  for(let it=0;it<80;it++){if(f1.d<f2.d){b=x2;x2=x1;f2=f1;x1=b-g*(b-a);f1=f(x1);}else{a=x1;x1=x2;f1=f2;x2=a+g*(b-a);f2=f(x2);}}
  const r=f1.d<f2.d?f1:f2;if(r.d<best.d)best={tau:x1,d:r.d,q:r.q};
  return best;
}
/* Nearest point of a B-spline surface to Y with (u, v) kept in its knot range: Gauss-Newton from
 * the seed, clamped, then a 1D refine along an edge it was clamped to. */
function nearSurf(s,Y,seed){
  const [u0,u1,v0,v1]=range(s);let u=seed.u,v=seed.v;
  const cl=(x,a,b)=>Math.min(b,Math.max(a,x));
  for(let it=0;it<200;it++){const e=dersIn(s,u,v),r=sub(Y,e.S),a=dot(e.Su,e.Su),b=dot(e.Su,e.Sv),c=dot(e.Sv,e.Sv),det=a*c-b*b;
    const x=dot(r,e.Su),y=dot(r,e.Sv);let du=(c*x-b*y)/det,dv=(a*y-b*x)/det;
    let nu=cl(u+du,u0,u1),nv=cl(v+dv,v0,v1);
    if(nu!==u+du&&nv===v+dv){nv=cl(v+y/c,v0,v1);}       // clamped in u: slide in v alone
    else if(nv!==v+dv&&nu===u+du){nu=cl(u+x/a,u0,u1);}  // clamped in v: slide in u alone
    if(Math.abs(nu-u)<1e-15&&Math.abs(nv-v)<1e-15){u=nu;v=nv;break;}u=nu;v=nv;}
  const p=dersIn(s,u,v).S;return {u,v,d:dist(p,Y),p};
}
module.exports.contactCurveDist=contactCurveDist;module.exports.nearSurf=nearSurf;

/* ---- exact spine of a ball of radius r rolling between a parametric offset and a crease ----
 * Ball centre c = SA(uA,vA) + dA nA (the support offset by the ball), crease point k = SK1 + dK1 nK1
 * = SK2 + dK2 nK2, with |c - k| = r and c - k normal to the crease there (the ball touches the crease
 * at its nearest point). at(X, seed, mode) adds (c - X).T = 0, T = nA x (c - k): the station whose
 * normal plane holds X. Returns c, qA = the contact on support 0 (SA + d0 nA), qB = k, T, residual. */
function creaseBall(sA,dA,d0,sK1,dK1,sK2,dK2,r,model){
  const ra=range(sA),rb=range(sK1),rc=range(sK2),h=[(ra[1]-ra[0])*1e-8,(ra[3]-ra[2])*1e-8,(rb[1]-rb[0])*1e-8,(rb[3]-rb[2])*1e-8,(rc[1]-rc[0])*1e-8,(rc[3]-rc[2])*1e-8];
  const crease=twoOffsetSpine(sK1,dK1,sK2,dK2,model);
  const parts=x=>{const A=off(sA,dA,x[0],x[1],model),K1=off(sK1,dK1,x[2],x[3],model),K2=off(sK2,dK2,x[4],x[5],model);return {A,K1,K2};};
  const eqs=(x,X)=>{const {A,K1,K2}=parts(x),k=K1.p,w=sub(A.p,k),Kt=unit(cross(K1.n,K2.n)),Ts=unit(cross(A.n,w));
    return [...sub(K1.p,K2.p),norm(w)-r,dot(w,Kt),dot(sub(A.p,X),Ts)];};
  function seedFor(X){const A=nearOff(sA,dA,X,model,{pad:0.05,grid:60});const q=crease.at(off(sA,dA,A.u,A.v,model).p);return [A.u,A.v,...q.x];}
  function at(X,seed,mode){
    let x0=seed&&mode==='direct'?seed:seed?(()=>{const A=nearOff(sA,dA,X,model,{seed:{u:seed[0],v:seed[1]}});return [A.u,A.v,...seed.slice(2)];})():seedFor(X);
    let r1=lm(x=>eqs(x,X),x0,{h,maxIt:200});
    if(mode!=='direct'&&r1.res>1e-13){const r2=lm(x=>eqs(x,X),seedFor(X),{h,maxIt:200});if(r2.res<r1.res)r1=r2;}
    const {A,K1,K2}=parts(r1.x),w=sub(A.p,K1.p);
    return {x:r1.x,c:A.p,k:K1.p,qA:add(A.p,mul(A.n,d0-dA)),qB:K1.p,T:unit(cross(A.n,w)),res:r1.res,gap:dist(K1.p,K2.p),out:[A.out,K1.out,K2.out]};
  }
  return {at,seedFor,crease};
}
module.exports.creaseBall=creaseBall;
