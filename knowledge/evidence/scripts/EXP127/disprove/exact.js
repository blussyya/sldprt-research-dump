// Own exact rolling-ball solver for the faces under test. Not the converter's corrector or foot:
// a ball configuration is solved as one Newton system on the support parameters,
//   S0(u0,v0) + a0 N0(u0,v0) = S1(u1,v1) + a1 N1(u1,v1)       (the centre, reached from both sides)
//   (c - g) . T = 0                                            (the station plane)
// so the contact points are S0(u0,v0) and S1(u1,v1) themselves, not feet found afterwards.
// A support can be a B-surface, an offset of one (basis + d N), or a crease (a radius-0 blend: the
// curve where its own two supports meet); for a crease the unknowns are a crease point X (on both of
// the crease's supports), with |c - X| = r and (c - X) normal to the crease's tangent.
'use strict';
const {surf,add,sub,mul,dot,cross,norm,unit,dist}=require('./nurbs');

// A support as a parametric surface with normal: P(u,v), N(u,v). Offsets add d N.
function sheet(S){
  if(S.type==='bspline')return {kind:'surf',S,d:0,ev:(u,v)=>{const e=surf(S,u,v);const n=unit(cross(e.du,e.dv));return {p:e.p,n,du:e.du,dv:e.dv,out:e.out};}};
  // the offset runs along the basis's normal as its sense gives it (a '-' basis reverses it); the
  // spine charts are the control for this (control1.js (b): chart points exactly r off)
  if(S.type==='offset'&&S.basis.type==='bspline'){const B=S.basis,d=S.basis.sense===-1?-S.d:S.d;
    return {kind:'surf',S:B,d,ev:(u,v)=>{const e=surf(B,u,v);const n=unit(cross(e.du,e.dv));return {p:add(e.p,mul(n,d)),n,du:e.du,dv:e.dv,out:e.out};}};}
  // analytic supports, own parametrisations (only p and a consistent normal matter here; the
  // offset signs come from the spine chart). Ranges are nominal, for seeding grids.
  const fr=(n,x)=>{const y=cross(n,x);return [x,y];};
  const wrap=(ev,ur,vr)=>({kind:'surf',S:{ku:[ur[0],ur[1]],kv:[vr[0],vr[1]],du:0,dv:0,ctrl:[[0]]},d:0,analytic:true,ev});
  if(S.type==='plane'){const [x,y]=fr(S.n,S.x);return wrap((u,v)=>({p:add(S.p,add(mul(x,u),mul(y,v))),n:S.n,out:false}),[-0.2,0.2],[-0.2,0.2]);}
  if(S.type==='cylinder'){const [x,y]=fr(S.a,S.x);return wrap((u,v)=>{const q=add(mul(x,Math.cos(u)),mul(y,Math.sin(u)));return {p:add(S.p,add(mul(q,S.r),mul(S.a,v))),n:q,out:false};},[0,2*Math.PI],[-0.2,0.2]);}
  if(S.type==='sphere'){const [x,y]=fr(S.a,S.x);return wrap((u,v)=>{const q=add(mul(add(mul(x,Math.cos(u)),mul(y,Math.sin(u))),Math.cos(v)),mul(S.a,Math.sin(v)));return {p:add(S.c,mul(q,S.r)),n:q,out:false};},[0,2*Math.PI],[-1.5,1.5]);}
  if(S.type==='torus'){const [x,y]=fr(S.a,S.x);return wrap((u,v)=>{const q=add(mul(x,Math.cos(u)),mul(y,Math.sin(u))),m=add(mul(q,Math.cos(v)),mul(S.a,Math.sin(v)));return {p:add(add(S.c,mul(q,S.R)),mul(m,S.r)),n:m,out:false};},[0,2*Math.PI],[0,2*Math.PI]);}
  if(S.type==='cone'){const [x,y]=fr(S.a,S.x),ta=Math.tan(S.angle),ca=Math.cos(S.angle),sa=Math.sin(S.angle);
    // v along the axis: radius r + v tan(angle); normal outward tilted back along the axis
    return wrap((u,v)=>{const q=add(mul(x,Math.cos(u)),mul(y,Math.sin(u)));return {p:add(S.p,add(mul(q,S.r+v*ta),mul(S.a,v))),n:unit(sub(mul(q,ca),mul(S.a,sa))),out:false};},[0,2*Math.PI],[-0.1,0.1]);}
  if(S.type==='offset'){const B=sheet(S.basis),d=S.basis.sense===-1?-S.d:S.d;
    return {...B,d,ev:(u,v)=>{const e=B.ev(u,v);return {...e,p:add(e.p,mul(e.n,d))};}};}
  throw Error('sheet: unsupported '+S.type);
}
// Solve a small dense linear system (Gaussian elimination with partial pivoting).
function solve(A,b){const n=b.length;A=A.map(r=>r.slice());b=b.slice();
  for(let k=0;k<n;k++){let m=k;for(let i=k+1;i<n;i++)if(Math.abs(A[i][k])>Math.abs(A[m][k]))m=i;
    [A[k],A[m]]=[A[m],A[k]];[b[k],b[m]]=[b[m],b[k]];const piv=A[k][k];if(!piv)throw Error('singular');
    for(let i=k+1;i<n;i++){const f=A[i][k]/piv;if(!f)continue;for(let j=k;j<n;j++)A[i][j]-=f*A[k][j];b[i]-=f*b[k];}}
  const x=new Array(n);for(let k=n-1;k>=0;k--){let s=b[k];for(let j=k+1;j<n;j++)s-=A[k][j]*x[j];x[k]=s/A[k][k];}return x;}
// Newton with a central-difference Jacobian. h[i]: step per unknown.
function newton(F,x,h,maxIt){let r=F(x),nr=Math.hypot(...r),best={x,nr},stall=0,it=0;
  for(;it<(maxIt||60);it++){const n=x.length,J=[...Array(r.length)].map(()=>new Array(n));
    for(let j=0;j<n;j++){const xp=x.slice(),xm=x.slice();xp[j]+=h[j];xm[j]-=h[j];const fp=F(xp),fm=F(xm);for(let i=0;i<r.length;i++)J[i][j]=(fp[i]-fm[i])/(2*h[j]);}
    let dx;try{dx=solve(J,r.map(v=>-v));}catch(e){break;}
    x=x.map((v,i)=>v+dx[i]);r=F(x);nr=Math.hypot(...r);
    if(nr<best.nr){best={x,nr};stall=0;}else stall++;
    if(best.nr<1e-17||stall>=3)break;}
  return {x:best.x,res:best.nr,it};}
// Grid + Gauss-Newton foot of p on a sheet (own; used for seeding and for the cross-check).
function foot(sh,p,seed){const S=sh.S,nu=S.ctrl.length-1,nv=S.ctrl[0].length-1,u0=S.ku[S.du],u1=S.ku[nu+1],v0=S.kv[S.dv],v1=S.kv[nv+1];
  let u,v;if(seed){[u,v]=seed;}else{let bd=Infinity;const K=60;
    for(let i=0;i<=K;i++)for(let j=0;j<=K;j++){const uu=u0+(u1-u0)*i/K,vv=v0+(v1-v0)*j/K,d=dist(sh.ev(uu,vv).p,p);if(d<bd){bd=d;u=uu;v=vv;}}}
  for(let it=0;it<200;it++){const e=sh.ev(u,v);
    // tangent vectors of the sheet itself (an offset's differ from the basis's): difference the sheet
    const hu=(u1-u0)*1e-7,hv=(v1-v0)*1e-7;const pu=mul(sub(sh.ev(u+hu,v).p,sh.ev(u-hu,v).p),1/(2*hu)),pv=mul(sub(sh.ev(u,v+hv).p,sh.ev(u,v-hv).p),1/(2*hv));
    const w=sub(p,e.p),a=dot(pu,pu),b=dot(pu,pv),c=dot(pv,pv),g1=dot(w,pu),g2=dot(w,pv),det=a*c-b*b;
    const du=(c*g1-b*g2)/det,dv=(a*g2-b*g1)/det;u+=du;v+=dv;if(Math.abs(du)<1e-15*(u1-u0)&&Math.abs(dv)<1e-15*(v1-v0))break;}
  const e=sh.ev(u,v);return {u,v,p:e.p,n:e.n,d:dot(sub(p,e.p),e.n),out:e.out};}

// A crease: the curve where two sheets meet. Unknowns (ua,va,ub,vb).
function crease(B){const A=sheet(B.surfaces[0]),C=sheet(B.surfaces[1]);return {kind:'crease',A,C};}
function spans(sh){const S=sh.S,nu=S.ctrl.length-1,nv=S.ctrl[0].length-1;return [S.ku[nu+1]-S.ku[S.du],S.kv[nv+1]-S.kv[S.dv]];}

// The solver for one blend. sup: [support0, support1] as in the file. a: signed offsets so that the
// centre is P_i + a_i N_i (found from the spine's chart by the caller).
function blendSolver(sup,r,a){
  const kinds=sup.map(S=>S.type==='blend'&&Math.abs(S.range[0])<1e-12&&Math.abs(S.range[1])<1e-12?crease(S):sheet(S));
  // unknown layout: for a sheet 2 params, for a crease 4
  const nOf=k=>k.kind==='crease'?4:2;
  const H=k=>k.kind==='crease'?[...spans(k.A),...spans(k.C)].map(x=>x*1e-7):spans(k).map(x=>x*1e-7);
  // contact point and, for a sheet, centre; for a crease, residuals that put X on both its sheets
  function side(k,x,i){
    if(k.kind==='surf'){const e=k.ev(x[0],x[1]);return {P:e.p,n:e.n,c:add(e.p,mul(e.n,a[i])),res:[],out:e.out};}
    const ea=k.A.ev(x[0],x[1]),ec=k.C.ev(x[2],x[3]);const X=mul(add(ea.p,ec.p),0.5);
    return {P:X,t:unit(cross(ea.n,ec.n)),res:sub(ea.p,ec.p),out:ea.out||ec.out};}
  const n0=nOf(kinds[0]),n1=nOf(kinds[1]);
  // st(c, P0, P1): the station equation (zero on the wanted section)
  function Fv(x,st){const s0=side(kinds[0],x.slice(0,n0),0),s1=side(kinds[1],x.slice(n0),1);
    if(s0.c&&s1.c)return [...sub(s0.c,s1.c),st(s0.c,s0.P,s1.P)];
    const sh=s0.c?s0:s1,cr=s0.c?s1:s0;const w=sub(sh.c,cr.P);
    return [...cr.res,dot(w,cr.t),norm(w)-r,st(sh.c,s0.P,s1.P)];}
  // for a crease side, n is the direction from its contact to the centre (the pipe's normal)
  function state(x){const s0=side(kinds[0],x.slice(0,n0),0),s1=side(kinds[1],x.slice(n0),1);const c=s0.c||s1.c;
    const n=[s0.n||unit(sub(c,s0.P)),s1.n||unit(sub(c,s1.P))].map((v,i)=>(i===0?s0:s1).n?v:mul(v,-1));return {c,P:[s0.P,s1.P],n,out:s0.out||s1.out};}
  const h=[...H(kinds[0]),...H(kinds[1])];
  // seed: feet of a guess centre on the sheets (for a crease, feet on its two sheets)
  function seed(g){const x=[];for(const k of kinds){
      if(k.kind==='surf'){const f=foot(k,g);x.push(f.u,f.v);}
      else{let X=g;let fa,fc;for(let it=0;it<30;it++){fa=foot(k.A,X,fa&&[fa.u,fa.v]);fc=foot(k.C,fa.p,fc&&[fc.u,fc.v]);X=fc.p;}x.push(fa.u,fa.v,fc.u,fc.v);}}
    return x;}
  // ball at station plane through g normal to T, starting from x (or seeded from g)
  function ballSt(st,x){const r1=newton(y=>Fv(y,st),x,h,80);const f=state(r1.x);
    return {x:r1.x,res:r1.res,it:r1.it,c:f.c,P:f.P,n:f.n,out:f.out};}
  function ball(g,T,x){if(!x)x=seed(g);return ballSt((c)=>dot(sub(c,g),T),x);}
  return {ball,ballSt,kinds,seed,state};
}
module.exports={blendSolver,sheet,foot,newton,solve};
