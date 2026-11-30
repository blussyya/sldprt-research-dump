// Measure a fitted blend surface's boundary rows against the exact contact curves, both ways, with
// the own evaluator (nurbs.js) and the own ball solver (exact.js), stations from march.js.
//   row -> contact: each row point X to the nearest point of the exact contact curve (1D Newton on
//                   the station, so the distance is across the curve; the along part is printed)
//   contact -> row: each exact contact point to the nearest point of the fitted row
//   spine:          the converter's fitted spine against the exact spine (does it double back?)
// usage: node measure.js <converter root> <part> <faceId> <fit.json> <march.json> <out.json> [nRow]
'use strict';
const fs=require('fs');const [R,part,fid,fitp,marchp,outp,nRowS]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const Nm=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const G=require(R+'/src/geom/eval');   // only for the evaluator cross-check (control)
const {surf,curve,dist,sub,add,mul,dot,cross,norm,unit}=require('./nurbs');const {blendSolver}=require('./exact');
const f=Nm.faces.find(x=>x.id===+fid),b=f.surface,r=Math.abs(b.range[0]);let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
const a=JSON.parse(fs.readFileSync(`/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out/signs-${fid}.json`));
const Sv=blendSolver(b.surfaces,r,a);
const FIT=JSON.parse(fs.readFileSync(fitp)),S=FIT.surface,M=JSON.parse(fs.readFileSync(marchp)).stations;
for(const m of M)m.n=Sv.state(m.x).n;
const Tlim=[sp.start,sp.end].find(x=>x&&x.type==='T');const T0=Tlim?Tlim.p:null;
// the exact spine's T end: the station nearest the file's T point (the spine passes it, see march)
let kT=-1;if(T0){let bd=Infinity;M.forEach((m,k)=>{const d=dist(m.c,T0);if(d<bd){bd=d;kT=k;}});}
const sT=kT>=0?M[kT].s:Infinity;
console.log('face',fid,'fit',fitp.split('/').pop(),'reported error',FIT.error,'spine fit error',FIT.spineFitError,'uRange',FIT.uRange);
if(T0)console.log('T end of the exact spine: station',kT,'s',sT.toExponential(7),'|c-T|',dist(M[kT].c,T0).toExponential(3),'normals angle',M[kT].ang.toExponential(3),'|P0-P1|',dist(M[kT].P[0],M[kT].P[1]).toExponential(3));
// face vertices: which stations they sit at
const verts=[...new Set(f.loops.flatMap(l=>l.coedges.flatMap(co=>Nm.edges.get(co.edge).v||[])))];
const vst=verts.map(v=>{const p=Nm.vertices.get(v).p;let bd=Infinity,bk=0;M.forEach((m,k)=>{for(const P of m.P){const d=dist(P,p);if(d<bd){bd=d;bk=k;}}});return {v,k:bk,s:M[bk].s,d:bd,tol:Nm.vertices.get(v).tolerance};});
vst.forEach(x=>console.log('vertex',x.v,'station',x.k,'s',x.s.toExponential(6),'off the contact curves',x.d.toExponential(3),'tolerance',x.tol));
const sFace=[Math.min(...vst.map(x=>x.s)),Math.max(...vst.map(x=>x.s))];
// control: own evaluator on the fitted surface vs the converter's
{let md=0;for(let k=0;k<=200;k++)for(const v of [0,0.37,1]){const u=k/200;md=Math.max(md,dist(surf(S,u,v).p,G.bsplineSurface({...S,uClosed:false,vClosed:false},u,v).p));}
  console.log('control: own vs converter evaluation of the fitted surface, max',md.toExponential(2),'m');}

const tanAt=B=>unit(cross(B.n[0],B.n[1]));
// exact configuration on the station plane through M[k].c + sig*T (T fixed per call)
function at(k,T,sig,x){const g=add(M[k].c,mul(T,sig));return Sv.ballSt(c=>dot(sub(c,g),T),x||M[k].x);}
function nearestStation(X,i){let bd=Infinity,bk=0;M.forEach((m,k)=>{const d=dist(m.P[i],X);if(d<bd){bd=d;bk=k;}});return bk;}
// arc length s of a configuration: s of station k plus its signed offset along T
// row point X against contact curve i: Newton on sig
function toContact(X,i,clampT){
  const k=nearestStation(X,i);let T=tanAt(M[k]);if(k+1<M.length&&dot(T,sub(M[k+1].c,M[k].c))<0)T=mul(T,-1);
  let sig=0,B=at(k,T,0),x=B.x;const hs=1e-8;
  for(let it=0;it<8;it++){const Bp=at(k,T,sig+hs,x),Bm=at(k,T,sig-hs,x);const d=mul(sub(Bp.P[i],Bm.P[i]),1/(2*hs));
    const step=dot(sub(X,B.P[i]),d)/dot(d,d);sig+=step;B=at(k,T,sig,x);x=B.x;if(Math.abs(step)<1e-13)break;}
  let s=M[k].s+sig;let clamped=false;
  if(clampT&&s>sT){clamped=true;B=M[kT];s=sT;}
  const w=sub(X,B.P[i]),n=B.n[i]||null;
  // along: against the contact tangent there
  const Bp=at(k,T,sig+1e-8,x),Bm=at(k,T,sig-1e-8,x),t=unit(sub(Bp.P[i],Bm.P[i]));
  const along=dot(w,t),nrm=n?dot(w,n):0,across=Math.sqrt(Math.max(0,dot(w,w)-along*along-nrm*nrm));
  return {d:norm(w),along,nrm,inSurf:across,s,c:B.c,res:B.res,clamped,dT:T0?dist(B.c,T0):null};
}
// fitted spine
const SPN=FIT.spine,[t0,t1]=FIT.uRange;
const spinePt=t=>SPN.type==='bspline'?curve(SPN,t).p:null;
const out={face:+fid,fit:fitp,error:FIT.error,sT,sFace,rows:[[],[]],back:[[],[]],spine:[]};
// sample parameters: uniform plus log-spaced towards both ends
const nRow=+(nRowS||3000);const us=new Set();for(let k=0;k<=nRow;k++)us.add(k/nRow);
for(let e=-10;e<=-2;e+=0.125){us.add(Math.pow(10,e));us.add(1-Math.pow(10,e));}
// extra: the first and last 0.3% of the rows, every 5e-6 in u
for(let k=1;k<600;k++){us.add(k*5e-6);us.add(1-k*5e-6);}
let U=[...us].sort((x,y)=>x-y);
// UR=lo,hi,step: only these u (a dense look at one stretch of the rows)
if(process.env.UR){const [lo,hi,st]=process.env.UR.split(',').map(Number);U=[];for(let u=lo;u<=hi+1e-15;u+=st)U.push(u);}
if(SPN.type==='bspline'){
  // fitted spine vs exact: per fitted point, the exact spine point on the plane normal to the exact tangent
  for(const u of U){const t=t0+(t1-t0)*u,P=spinePt(t);let bd=Infinity,bk=0;M.forEach((m,k)=>{const d=dist(m.c,P);if(d<bd){bd=d;bk=k;}});
    let T=tanAt(M[bk]);if(bk+1<M.length&&dot(T,sub(M[bk+1].c,M[bk].c))<0)T=mul(T,-1);
    const sig=dot(sub(P,M[bk].c),T),B=at(bk,T,sig);out.spine.push({u,t,d:dist(P,B.c),s:M[bk].s+sig,dT:T0?dist(P,T0):null,res:B.res});}
}
for(const i of [0,1])for(const u of U){const X=surf(S,u,i).p;const m=toContact(X,i,true);out.rows[i].push({u,...m});}
// contact -> row: exact contact points of every station inside the fitted range of stations
const sR=[Math.min(...out.rows[0].concat(out.rows[1]).map(q=>q.s)),Math.max(...out.rows[0].concat(out.rows[1]).map(q=>q.s))];
for(const i of [0,1]){let uu=0;
  for(const [k,m] of M.entries()){if(m.s<sR[0]-1e-9||m.s>Math.min(sR[1],sT)+1e-12)continue;
    // nearest u on the row: grid then Newton along u
    let bu=0,bd=Infinity;for(let j=0;j<=400;j++){const d=dist(surf(S,j/400,i).p,m.P[i]);if(d<bd){bd=d;bu=j/400;}}
    for(let it=0;it<30;it++){const e=surf(S,bu,i),w=sub(m.P[i],e.p),st=dot(w,e.du)/dot(e.du,e.du);bu=Math.min(1,Math.max(0,bu+st));if(Math.abs(st)<1e-15)break;}
    const d=dist(surf(S,bu,i).p,m.P[i]);out.back[i].push({k,s:m.s,u:bu,d,dT:T0?dist(m.c,T0):null});}}
const fmt=x=>x.toExponential(2);
// u on each row where it passes the exact contact point at each vertex's station (the face's trim)
out.vertexU=vst.map(x=>{const m=M[x.k];return [0,1].map(i=>{let bu=0,bd=Infinity;for(let j=0;j<=2000;j++){const d=dist(surf(S,j/2000,i).p,m.P[i]);if(d<bd){bd=d;bu=j/2000;}}
  for(let it=0;it<40;it++){const e=surf(S,bu,i),w=sub(m.P[i],e.p),st=dot(w,e.du)/dot(e.du,e.du);bu=Math.min(1,Math.max(0,bu+st));if(Math.abs(st)<1e-16)break;}return bu;});});
vst.forEach((x,j)=>console.log('vertex',x.v,'station s',x.s.toExponential(7),'is at u',out.vertexU[j].map(v=>v.toExponential(4)).join(' / '),'on rows 0 / 1'));
{const uLo=Math.min(...out.vertexU.map(q=>Math.max(...q))),uHi=Math.max(...out.vertexU.map(q=>Math.min(...q)));
  for(const i of [0,1]){const inF=out.rows[i].filter(q=>q.u>=uLo&&q.u<=uHi),outF=out.rows[i].filter(q=>q.u<uLo||q.u>uHi);
    const w=inF.reduce((x,y)=>y.d>x.d?y:x,{d:0,u:0});const w2=outF.reduce((x,y)=>y.d>x.d?y:x,{d:0,u:0});
    console.log(`row v=${i} between the vertices' u [${uLo.toExponential(4)}, ${uHi.toExponential(4)}]: n ${inF.length}, max ${fmt(w.d)} at u ${w.u.toExponential(4)}, over 1e-8: ${inF.filter(q=>q.d>1e-8).length}; outside: n ${outF.length}, max ${fmt(w2.d)} at u ${w2.u.toExponential(4)}, over 1e-8: ${outF.filter(q=>q.d>1e-8).length}`);}}
fs.writeFileSync(outp,JSON.stringify(out));
// summary
const bins=T0?[[0,2.3e-6],[2.3e-6,5e-6],[5e-6,2e-5],[2e-5,1e-4],[1e-4,1]]:[[0,1]];
for(const i of [0,1]){
  const rows=out.rows[i];const inFace=q=>q.s>=sFace[0]-1e-9&&q.s<=sFace[1]+1e-9;
  console.log(`row v=${i}: ${rows.length} points; max d ${fmt(Math.max(...rows.map(q=>q.d)))}, in face ${fmt(Math.max(0,...rows.filter(inFace).map(q=>q.d)))}, margin ${fmt(Math.max(0,...rows.filter(q=>!inFace(q)).map(q=>q.d)))}; over 1e-8: ${rows.filter(q=>q.d>1e-8).length}; clamped at T: ${rows.filter(q=>q.clamped).length}; max |along| ${fmt(Math.max(...rows.filter(q=>!q.clamped).map(q=>Math.abs(q.along))))}; max solver res ${fmt(Math.max(...rows.map(q=>q.res)))}`);
  if(T0)for(const [lo,hi] of bins){const sel=rows.filter(q=>sT-q.s>=lo&&sT-q.s<hi);if(!sel.length)continue;
    const w=sel.reduce((x,y)=>y.d>x.d?y:x);console.log(`   arc to the exact T end in [${fmt(lo)},${fmt(hi)}): n ${sel.length}, max d ${fmt(w.d)} (normal ${fmt(w.nrm)}, in-surface ${fmt(w.inSurf)}, along ${fmt(w.along)}${w.clamped?', past the T end':''}) at u ${w.u.toExponential(3)}, over 1e-8: ${sel.filter(q=>q.d>1e-8).length}`);}
  if(T0)for(const [lo,hi] of bins){const sel=rows.filter(q=>q.dT>=lo&&q.dT<hi);if(!sel.length)continue;
    const w=sel.reduce((x,y)=>y.d>x.d?y:x);console.log(`   |c-T| (euclidean) in [${fmt(lo)},${fmt(hi)}): n ${sel.length}, max d ${fmt(w.d)} (normal ${fmt(w.nrm)}, in-surface ${fmt(w.inSurf)}, along ${fmt(w.along)}) at u ${w.u.toExponential(3)}, over 1e-8: ${sel.filter(q=>q.d>1e-8).length}`);}
  const bk=out.back[i];if(bk.length){const w=bk.reduce((x,y)=>y.d>x.d?y:x);
    console.log(`   contact -> row: ${bk.length} stations, max ${fmt(w.d)} at s ${w.s.toExponential(6)} |c-T| ${w.dT===null?'-':fmt(w.dT)}; over 1e-8: ${bk.filter(q=>q.d>1e-8).length}; max with |c-T| > 2.3e-6: ${fmt(Math.max(0,...bk.filter(q=>q.dT===null||q.dT>2.3e-6).map(q=>q.d)))}`);}
}
if(out.spine.length){const w=out.spine.reduce((x,y)=>y.d>x.d?y:x);console.log(`fitted spine vs exact: max ${fmt(w.d)} at u ${w.u.toExponential(3)} (|P-T| ${w.dT===null?'-':fmt(w.dT)})`);
  // does the fitted spine double back: exact station s against u
  let back=0,firstBack=null;for(let k=1;k<out.spine.length;k++){const ds=out.spine[k].s-out.spine[k-1].s;if(ds*(out.spine[out.spine.length-1].s-out.spine[0].s)<0){back++;if(firstBack===null)firstBack=out.spine[k];}}
  console.log('fitted spine samples whose exact station runs backwards:',back,firstBack?`first at u ${firstBack.u.toExponential(3)} s ${firstBack.s.toExponential(7)}`:'');}
