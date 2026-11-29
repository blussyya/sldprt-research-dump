// EXP-126: fit one blend contact edge as the resolve does (Fit.edgeCurve -> contactEdge) and log the
// contact feet it asks for on the support: each call whose foot is more than 1e-6 m off the ball's
// radius, with its seed and the unseeded foot for comparison, and the totals. Also each foot's
// tangency: the cosine between p - foot and the surface's u and v derivatives, 0 at a true foot. A
// foot clamped to the range edge, short of the extension's foot, is near the radius but not tangent.
// CONV picks the converter.
// usage: node fit1371.js <part> <edge id>
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),Nt=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const M=Nt.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed),e=M.edges.get(+process.argv[3]);
let c=e.curve;if(c.type==='trimmed')c=c.basis;
const [S1,S2]=c.surfaces,bb=S1.type==='blendBound'?S1:S2,Sp=bb===S1?S2:S1,b=bb.blend,i=b.surfaces.indexOf(Sp)>=0?b.surfaces.indexOf(Sp):bb.boundary-1,sup=b.surfaces[i],r=Math.abs(b.range[0]);
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]),orig=G.surfaceInverse;let calls=0,bad=0,ms=0,worst=0,untangent=0,worstCos=0;const hist={};
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],nrm=a=>Math.hypot(...a),[[U0,U1],[V0,V1]]=G.surfaceRange(sup);
G.surfaceInverse=function(s,p,near){if(s!==sup)return orig.apply(this,arguments);const t=process.hrtime.bigint(),q=orig.apply(this,arguments);ms+=Number(process.hrtime.bigint()-t)/1e6;calls++;
  const E=G.surfaceEval(s,q.u,q.v),w=sub(p,E.p),d=nrm(w)-r;worst=Math.max(worst,Math.abs(d));
  const cs=Math.max(Math.abs(dot(w,E.du))/(nrm(w)*nrm(E.du)),Math.abs(dot(w,E.dv))/(nrm(w)*nrm(E.dv)));worstCos=Math.max(worstCos,cs);
  if(cs>1e-6){untangent++;const k=(q.u<U0-1e-12?'u<':q.u>U1+1e-12?'u>':q.u===U0?'u=lo':q.u===U1?'u=hi':'u in')+' '+(q.v<V0-1e-12?'v<':q.v>V1+1e-12?'v>':q.v===V0?'v=lo':q.v===V1?'v=hi':'v in');hist[k]=(hist[k]||0)+1;
    if(untangent<=15)console.log(JSON.stringify({call:calls,untangent:+cs.toExponential(2),d:+d.toExponential(3),u:q.u,v:q.v,seed:near&&{u:near.u,v:near.v}}));}
  if(Math.abs(d)>1e-6){bad++;if(bad<=40){const f=orig(s,p),df=dist(p,G.surfaceEval(s,f.u,f.v).p)-r;
    console.log(JSON.stringify({call:calls,d:+d.toExponential(3),u:+q.u.toFixed(6),v:+q.v.toFixed(6),seed:near&&{u:+near.u.toFixed(6),v:+near.v.toFixed(6)},fresh:{d:+df.toExponential(3),u:+f.u.toFixed(6),v:+f.v.toFixed(6)},p}));}}
  return q;};
const P=e.v.map(v=>M.vertices.get(v).p),t0=Date.now(),out=F.edgeCurve(e,c,P[0],P[1],{tolerance:1e-8});
console.log(`${R}\nedge ${e.id}: error ${out.error.toExponential(3)}, ${((Date.now()-t0)/1000).toFixed(1)} s; support calls ${calls} (${(ms/1000).toFixed(1)} s), over 1e-6 m off the radius ${bad}, worst ${worst.toExponential(3)}; not tangent (cosine over 1e-6) ${untangent}, worst ${worstCos.toExponential(2)}, by where the foot is: ${JSON.stringify(hist)}; range u ${U0}..${U1} v ${V0}..${V1}`);
