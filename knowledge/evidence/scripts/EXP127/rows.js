// EXP-127: a fitted blend's boundary rows against its supports' exact contacts. Fits the face
// (Fit.blendSurface), then at N points of u on each row v = 0 and v = 1: the spine station t of the
// row point (nearest point of the fitted spine), the row point's distance from the contact at that
// station, its distance across the contact curve (the part of that normal to the curve's tangent,
// which a row running ahead along the curve doesn't change), and its radial error. Also the
// stations of the face's vertices, to tell points inside the face from the fit's margins, and the
// worst across the curve with spine t under TZ (default 5e-4, under 1 µm from a T limit at t 0)
// left out. CONV picks the converter. usage: node rows.js <part> <face> [N]
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),Nt=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const M=Nt.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed),face=M.faces.find(x=>x.id===+process.argv[3]),N=+(process.argv[4]||2000);
const b=face.surface,r=Math.abs(b.range[0]),t0=Date.now(),out=F.blendSurface(b,face,M,{tolerance:1e-8}),surf=out.surface,sp=F.spineOf(b,1e-8).curve,[a,z]=out.uRange;
const dist=(p,q)=>Math.hypot(p[0]-q[0],p[1]-q[1],p[2]-q[2]);
const near=(X,ref)=>{let best=ref,bd=Infinity;for(let k=-20;k<=20;k++){const t=ref+(z-a)*k/(N*4),d=dist(X,G.curvePoint(sp,t));if(d<bd){bd=d;best=t;}}
  let lo=best-(z-a)/(N*4),hi=best+(z-a)/(N*4);for(let k=0;k<80;k++){const m1=lo+(hi-lo)*0.382,m2=lo+(hi-lo)*0.618;if(dist(X,G.curvePoint(sp,m1))<dist(X,G.curvePoint(sp,m2)))hi=m2;else lo=m1;}return (lo+hi)/2;};
const vs=[];for(const l of face.loops)for(const co of l.coedges){const e=M.edges.get(co.edge);if(e.v)for(const v of e.v)vs.push(G.curveProject(sp,M.vertices.get(v).p).t);}
const fa=Math.min(...vs),fz=Math.max(...vs);
console.log(`${R}: face ${face.id} fit error ${out.error.toExponential(3)}, ${surf.ctrl.length} sections, ${((Date.now()-t0)/1000).toFixed(1)} s; fit covers spine t ${a.toFixed(6)}..${z.toFixed(6)}, the face's vertices at ${fa.toFixed(6)}..${fz.toFixed(6)}`);
const cache=new Map();
const TZ=+(process.env.TZ_T||5e-4);
for(const v of [0,1]){let worstIn={d:0},worstOut={d:0},over=0,overIn=0,rad=0,lat={d:0},latT={d:0},latOver=0;const rows=[];
  for(let k=0;k<=N;k++){const u=k/N,X=G.bsplineSurface(surf,u,v).p,t=near(X,a+(z-a)*u),C=G.curvePoint(sp,t),Q=F.contactOf?null:null;
    const P=v===0?contactPoint(0,C):contactPoint(1,C),d=dist(X,P),rr=Math.abs(dist(X,C)-r);rad=Math.max(rad,rr);
    const h=(z-a)*1e-5,Pa=contactPoint(v,G.curvePoint(sp,t-h)),Pb=contactPoint(v,G.curvePoint(sp,t+h)),T0=[Pb[0]-Pa[0],Pb[1]-Pa[1],Pb[2]-Pa[2]],nT=Math.hypot(...T0),T=T0.map(x=>x/nT);
    const w=[X[0]-P[0],X[1]-P[1],X[2]-P[2]],al=w[0]*T[0]+w[1]*T[1]+w[2]*T[2],dl=Math.hypot(w[0]-al*T[0],w[1]-al*T[1],w[2]-al*T[2]);
    if(t>=fa&&t<=fz){if(t>=TZ){if(dl>lat.d)lat={d:dl,u,t};if(dl>1e-8)latOver++;}else if(dl>latT.d)latT={d:dl,u,t};}
    const inside=t>=fa&&t<=fz;if(d>1e-8){over++;if(inside)overIn++;}
    if(inside&&d>worstIn.d)worstIn={d,u,t};if(!inside&&d>worstOut.d)worstOut={d,u,t};
    if(k%Math.round(N/20)===0)rows.push(`  u ${u.toFixed(3)} t ${t.toFixed(6)}${inside?'':' (margin)'} row to contact ${d.toExponential(2)} across ${dl.toExponential(2)} radial ${rr.toExponential(2)}`);}
  console.log(`row v = ${v}: worst inside the face ${worstIn.d.toExponential(3)} at u ${worstIn.u&&worstIn.u.toFixed(4)} t ${worstIn.t&&worstIn.t.toFixed(6)}; in the margins ${worstOut.d.toExponential(3)} at u ${worstOut.u&&worstOut.u.toFixed(4)}; ${over} of ${N+1} over 1e-8 (${overIn} inside); radial worst ${rad.toExponential(2)}`);
  console.log(`row v = ${v} across the contact curve, inside the face: worst ${lat.d.toExponential(3)} at u ${lat.u&&lat.u.toFixed(4)} t ${lat.t&&lat.t.toFixed(6)}, ${latOver} over 1e-8; with spine t under ${TZ} (left out): worst ${latT.d.toExponential(3)}`);
  for(const l of rows)console.log(l);}
function contactPoint(i,C){const Sx=b.surfaces[i];
  if(Sx.type==='blend'&&Math.abs(Sx.range[0])<1e-12&&Math.abs(Sx.range[1])<1e-12){const k=F.spineOf(Sx,1e-10).curve;return G.curvePoint(k,G.curveProject(k,C).t);}
  const q=G.surfaceInverse(Sx,C,cache.get(Sx));cache.set(Sx,q);return G.surfaceEval(Sx,q.u,q.v).p;}
