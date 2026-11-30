// Exact spine and contact curves, solved here from the supports (own evaluator, own Newton).
//   two B-surface supports (faces 2664, 13194): unknowns (u0,v0,u1,v1);
//     S0 + s0 r n0 = S1 + s1 r n1, and the centre in a station plane (g, T).
//     Contacts: S0(u0,v0) and S1(u1,v1). Spine: the common offset point.
//   offset support + crease (face 13093): unknowns (u,v) on the base B of support 0, (a,b) on A,
//     (c,d) on D, where the crease K = A + kA nA = D; centre C = B + kC nB; |C - K| = r;
//     (C - K).(nA x nD) = 0 (K is the foot of C on the crease); C in the station plane.
//     Contacts: B + k0 nB (support 0) and K (support 1).
// The offset distances and sides come from the file (d times the basis sense, along the natural
// normal); ctl1.js shows Parasolid's own chart points sit at exactly those distances.
'use strict';
const L=require('./lib');
const {add,sub,mul,dot,cross,norm,unit,dist}=L;
const R0='/home/user/solidworks-converters';
const F='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
let model=null;
function load(){if(!model){const fs=require('fs');model=require(R0+'/src/brep/native').build(require(R0+'/src').readBrep(fs.readFileSync(F)).parsed);}return model;}
const span=s=>{const [[u0,u1],[v0,v1]]=L.prange(s);return [u1-u0,v1-v0];};

function setup(faceId,opt){
  const dr=(opt&&opt.dr)||[0,0];   // test only: move each support's offset by dr (m)
  const N=load(),face=N.faces.find(f=>f.id===faceId),b=face.surface;
  const r=Math.abs(b.range[0]);
  const spine=b.spine.type==='trimmed'?b.spine.basis:b.spine;
  if(b.surfaces.every(s=>s.type==='bspline')){
    // offsets of the spine: which support each offsets, and its side (d * basis sense)
    const sig=b.surfaces.map(S=>{const o=spine.surfaces.find(q=>q.type==='offset'&&q.basis===S);return Math.sign(o.d*o.basis.sense);});
    const [S0,S1]=b.surfaces,[a0,b0]=span(S0),[a1,b1]=span(S1),h=[a0*1e-7,b0*1e-7,a1*1e-7,b1*1e-7];
    const parts=x=>{const e0=L.normal(S0,x[0],x[1]),e1=L.normal(S1,x[2],x[3]);
      const C0=add(e0.p,mul(e0.n,sig[0]*(r+dr[0]))),C1=add(e1.p,mul(e1.n,sig[1]*(r+dr[1])));
      return {e0,e1,C0,C1,C:mul(add(C0,C1),0.5)};};
    const station=(x0,g,T)=>{
      const Fn=x=>{const q=parts(x);return [...sub(q.C0,q.C1),dot(sub(q.C,g),T)];};
      const res=L.newton(Fn,x0,h);const q=parts(res.x);
      return {x:res.x,res:res.res,C:q.C,P:[q.e0.p,q.e1.p],n:[q.e0.n,q.e1.n],tan:unit(cross(q.e0.n,q.e1.n))};};
    const seed=g=>{const f0=L.foot(S0,g),f1=L.foot(S1,g);return [f0.u,f0.v,f1.u,f1.v];};
    return {kind:'two',face,b,r,sig,S:[S0,S1],spine,station,seed,h};
  }
  // offset support + crease
  const off0=b.surfaces[0],crease=b.surfaces[1];
  if(off0.type!=='offset'||crease.type!=='blend'||crease.range[0]!==0)throw Error('unexpected supports');
  const B=off0.basis,k0=off0.d*B.sense;
  const spOff=spine.surfaces.find(q=>q.type==='offset'&&q.basis.ctrl===B.ctrl||q.type==='offset'&&JSON.stringify(q.basis.ctrl)===JSON.stringify(B.ctrl));
  const kC=spOff.d*spOff.basis.sense;
  const Ksp=crease.spine.type==='trimmed'?crease.spine.basis:crease.spine;
  const oA=Ksp.surfaces.find(q=>q.type==='offset'),A=oA.basis,kA=oA.d*A.sense,D=Ksp.surfaces.find(q=>q.type==='bspline');
  const [bu,bv]=span(B),[au,av]=span(A),[du_,dv_]=span(D),h=[bu*1e-7,bv*1e-7,au*1e-7,av*1e-7,du_*1e-7,dv_*1e-7];
  const parts=x=>{const eB=L.normal(B,x[0],x[1]),eA=L.normal(A,x[2],x[3]),eD=L.normal(D,x[4],x[5]);
    const C=add(eB.p,mul(eB.n,kC)),KA=add(eA.p,mul(eA.n,kA)),K=mul(add(KA,eD.p),0.5);
    return {eB,eA,eD,C,KA,KD:eD.p,K,P0:add(eB.p,mul(eB.n,k0)),tK:unit(cross(eA.n,eD.n))};};
  const station=(x0,g,T)=>{
    const Fn=x=>{const q=parts(x),w=sub(q.C,q.K);return [...sub(q.KA,q.KD),norm(w)-r,dot(w,q.tK),dot(sub(q.C,g),T)];};
    const res=L.newton(Fn,x0,h);const q=parts(res.x);
    // spine tangent: the centre moves along the intersection of the offset of B (normal nB) and
    // the pipe round K (normal along C - K)
    return {x:res.x,res:res.res,C:q.C,P:[q.P0,q.K],n:[q.eB.n,unit(sub(q.C,q.K))],tan:unit(cross(q.eB.n,unit(sub(q.C,q.K)))),K:q.K,tK:q.tK};};
  // crease point alone (for the crease chart control): (a,b,c,d), K in plane (g,T)
  const creaseAt=(x0,g,T)=>{const hh=h.slice(2);
    const Fn=x=>{const eA=L.normal(A,x[0],x[1]),eD=L.normal(D,x[2],x[3]),KA=add(eA.p,mul(eA.n,kA));return [...sub(KA,eD.p),dot(sub(mul(add(KA,eD.p),0.5),g),T)];};
    const res=L.newton(Fn,x0,hh);const eA=L.normal(A,res.x[0],res.x[1]),eD=L.normal(D,res.x[2],res.x[3]);
    return {x:res.x,res:res.res,K:mul(add(add(eA.p,mul(eA.n,kA)),eD.p),0.5)};};
  const seed=g=>{const fB=L.foot(B,g);const Kg=Ksp.chart.reduce((a,q)=>dist(q,g)<dist(a,g)?q:a);
    const fA=L.foot(A,Kg),fD=L.foot(D,Kg);return [fB.u,fB.v,fA.u,fA.v,fD.u,fD.v];};
  return {kind:'crease',face,b,r,k0,kC,kA,B,A,D,S:[B,A,D],spine,crease:Ksp,station,creaseAt,seed,h};
}

/* March the exact spine from the chart point nearest `from` in direction `dir`, with stations in
 * planes normal to the local tangent, until stop(st) is true. Step h (m), adaptive. */
function march(E,start,dir,hmax,stop,opts){
  opts=opts||{};
  let g=start,x=E.seed(g),T=unit(dir);
  let st=E.station(x,g,T);if(st.res>1e-14)throw Error('march: first station off ('+st.res+')');
  const out=[st];let t=dot(st.tan,dir)<0?mul(st.tan,-1):st.tan,h=opts.h0||hmax,prevX=null;
  for(let k=0;k<(opts.max||200000);k++){
    if(stop(st,out))break;
    let nx,ok=false;
    for(let tries=0;tries<40;tries++){
      const gp=add(st.C,mul(t,h));
      const x0=prevX?st.x.map((q,i)=>q+(st.x[i]-prevX[i])*(h/(opts.lastH||h))):st.x;
      nx=E.station(x0,gp,t);
      const step=dist(nx.C,st.C),turn=Math.acos(Math.min(1,Math.abs(dot(nx.tan,t))));
      if(nx.res<1e-14&&Math.abs(step-h)<0.2*h&&turn<(opts.maxTurn||0.02)){ok=true;break;}
      h/=2;if(h<(opts.hmin||1e-13))break;}
    if(!ok){out.stopped='no step at h='+h;break;}
    prevX=st.x;opts.lastH=h;
    const nt=dot(nx.tan,t)<0?mul(nx.tan,-1):nx.tan;
    st=nx;t=nt;out.push(st);
    h=Math.min(hmax,h*1.5);
    if(opts.hcap)h=Math.min(h,opts.hcap(st));
  }
  return out;
}
module.exports={setup,march,load};
