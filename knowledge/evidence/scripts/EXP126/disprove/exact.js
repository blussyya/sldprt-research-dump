// Exact spines, contacts and creases for the EXP126 disprove check, solved in the surfaces' own
// parameters (no nearest-point solver): a spine point of two offsets is O1(u1,v1) = O2(u2,v2) in a
// given plane. The converter instead finds feet (nearest points) and intersects distance levels.
//
//   twoOffsets(A, B)       A, B = {b: B-surface, s: signed offset along b's natural normal}
//   offsetCrease(A, K, r)  points at distance r from crease K (a twoOffsets curve) on offset A
// Each returns {solve(g, T, seed) -> state, tangent(state), point(state), seedAt(p)} where state
// carries the parameters x and the derived points. Extension rule past the knot ranges: `mode`.
'use strict';
const g=require('./geo');
const {add,sub,mul,dot,cross,norm,unit,dist}=g;
const hFor=b=>{const [[u0,u1],[v0,v1]]=g.range(b);return [1e-7*(u1-u0),1e-7*(v1-v0)];};

function twoOffsets(A,B,mode){
  mode=mode||'ab';
  const h=[...hFor(A.b),...hFor(B.b)];
  const pts=x=>{const a=g.offsetEval(A.b,A.s,x[0],x[1],mode),b=g.offsetEval(B.b,B.s,x[2],x[3],mode);return {a,b};};
  const state=x=>{const {a,b}=pts(x);return {x,c:mul(add(a.p,b.p),0.5),gap:dist(a.p,b.p),na:a.n,nb:b.n,baseA:a.base,baseB:b.base,outA:a.out,outB:b.out};};
  function solve(G,T,seed){
    const F=x=>{const {a,b}=pts(x);return [a.p[0]-b.p[0],a.p[1]-b.p[1],a.p[2]-b.p[2],dot(sub(a.p,G),T)];};
    const r=g.newton(F,seed,h,80);const s=state(r.x);s.res=r.res;return s;}
  const tangent=s=>unit(cross(s.na,s.nb));
  const seedAt=p=>{const fa=g.footS(A.b,p,mode,null,0.5),fb=g.footS(B.b,p,mode,null,0.5);return [fa.u,fa.v,fb.u,fb.v];};
  return {solve,tangent,seedAt,kind:'twoOffsets',A,B,mode};
}
// K: a twoOffsets crease; the ball centre c is on offset A and at distance r from K, in the plane
// normal to K's tangent at its foot. x = [uA, vA, ...K's 4 parameters]
function offsetCrease(A,K,r,mode){
  mode=mode||'ab';
  const h=[...hFor(A.b),...hFor(K.A.b),...hFor(K.B.b)];
  const st=x=>{const a=g.offsetEval(A.b,A.s,x[0],x[1],mode),k1=g.offsetEval(K.A.b,K.A.s,x[2],x[3],mode),k2=g.offsetEval(K.B.b,K.B.s,x[4],x[5],mode);
    const kp=mul(add(k1.p,k2.p),0.5),tk=unit(cross(k1.n,k2.n));return {a,k1,k2,kp,tk};};
  const state=x=>{const q=st(x);return {x,c:q.a.p,k:q.kp,tk:q.tk,na:q.a.n,baseA:q.a.base,gap:dist(q.k1.p,q.k2.p),outA:q.a.out};};
  function solve(G,T,seed){
    const F=x=>{const q=st(x),w=sub(q.a.p,q.kp);
      return [q.k1.p[0]-q.k2.p[0],q.k1.p[1]-q.k2.p[1],q.k1.p[2]-q.k2.p[2],norm(w)-r,dot(w,q.tk),dot(sub(q.a.p,G),T)];};
    const R=g.newton(F,seed,h,80);const s=state(R.x);s.res=R.res;return s;}
  // spine tangent: normal to A's normal and to the pipe's normal (c - k)
  const tangent=s=>unit(cross(s.na,unit(sub(s.c,s.k))));
  return {solve,tangent,kind:'offsetCrease',A,K,r,mode};
}
// March along a curve from state s0 (direction dir) with step h until past `end` (a point), or n
// steps. Returns states.
function march(C,s0,dir,h,end,maxN){
  const out=[s0];let s=s0,T=C.tangent(s);if(dot(T,dir)<0)T=mul(T,-1);
  for(let k=0;k<(maxN||100000);k++){
    if(end&&dot(sub(end,s.c),T)<=0)break;
    const prev=out.length>1?out[out.length-2].x:null;
    const seed=prev?s.x.map((z,i)=>2*z-prev[i]):s.x;
    let n=C.solve(add(s.c,mul(T,h)),T,seed);
    if(!(n.res<1e-14)){n=C.solve(add(s.c,mul(T,h)),T,s.x);}
    if(!(n.res<1e-14))throw Error('march: no point at step '+k+' res '+n.res);
    let T2=C.tangent(n);if(dot(T2,T)<0)T2=mul(T2,-1);
    out.push(n);s=n;T=T2;
  }
  return out;
}
// Point of curve C nearest X, seeded by state s (a nearby point): secant on the station s along a
// fixed plane normal, g(s) = (X - P(s)) . P'(s). pointOf(state) picks which point of the state
// (spine centre, contact, crease point); tangentOf(state) its tangent, or null to difference it.
function nearest(C,X,s,pointOf,tangentOf){
  pointOf=pointOf||(q=>q.c);
  const T0=C.tangent(s),P0=s.c;
  let seed=s.x;
  const at=t=>{const q=C.solve(add(P0,mul(T0,t)),T0,seed);seed=q.x;return q;};
  const dP=(t,q)=>{if(tangentOf)return tangentOf(q);const hh=2e-7,a=pointOf(C.solve(add(P0,mul(T0,t+hh)),T0,q.x)),b=pointOf(C.solve(add(P0,mul(T0,t-hh)),T0,q.x));return mul(sub(a,b),1/(2*hh));};
  const G=t=>{const q=at(t),P=pointOf(q),D=dP(t,q);return {q,v:dot(sub(X,P),unit(D)),P};};
  let t0=dot(sub(X,P0),T0),t1=t0+1e-6,a=G(t0),b=G(t1);
  for(let it=0;it<60;it++){
    if(Math.abs(b.v)<1e-17||b.v===a.v)break;
    const t2=t1-b.v*(t1-t0)/(b.v-a.v);t0=t1;a=b;t1=t2;b=G(t1);
    if(Math.abs(t1-t0)<1e-16)break;
  }
  return {state:b.q,P:b.P,d:dist(X,b.P),along:b.v,t:t1,res:b.q.res};
}
module.exports={twoOffsets,offsetCrease,march,nearest};
