// Fit edges 1371, 11196, 11197 and 11180 with one converter copy, the way procedural.resolve does
// (an SP_CURVE on a blend sees the fit of the face it bounds; a fit over the bar falls back to a fin
// on a surface that isn't a blend), and dump curves, reported errors, and the blend fits and
// spines (for seeding) to JSON for measure-edges.js.
// usage: node fit-edges.js <converter root> <out.json>
'use strict';
const fs=require('fs');
const [R,OUT]=[process.argv[2],process.argv[3]];
const PART='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const parsed=require(R+'/src').readBrep(fs.readFileSync(PART)).parsed;
const N=require(R+'/src/brep/native').build(parsed);
const Fit=require(R+'/src/brep/fit');
const tol=1e-8,faceOf=new Map(N.faces.map(f=>[f.id,f]));
const blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
const fits=new Map(),out={root:R,faces:{},edges:{}};
function faceFit(fid){if(fits.has(fid))return fits.get(fid);const f=faceOf.get(fid),t=Date.now(),r=Fit.blendSurface(f.surface,f,N,{tolerance:tol});
  fits.set(fid,r.surface);const s=r.surface;
  out.faces[fid]={seconds:(Date.now()-t)/1000,error:r.error,uRange:r.uRange,surface:{du:s.du,dv:s.dv,ctrl:s.ctrl,weights:s.weights,ku:s.ku,kv:s.kv},spine:Fit.spineOf(f.surface,tol).curve};
  console.log(`face ${fid}: blend fit ${out.faces[fid].seconds}s, reported error ${r.error}`);return s;}
for(const [eid,fid] of [[1371,null],[11196,13171],[11197,13171],[11180,13093]]){
  const e=N.edges.get(eid),P=id=>N.vertices.get(id).p,p0=P(e.v[0]),p1=P(e.v[1]);
  let c=e.curve;if(c.type==='trimmed')c=c.basis;
  if(c.type==='spcurve')c={...c,surface:faceFit(fid)};
  const fo={tolerance:tol,faceOf,vertexTolerance:e.v.map(v=>N.vertices.get(v).tolerance||0)};
  const t=Date.now();let r=Fit.edgeCurve(e,c,p0,p1,fo),fin=null;
  if(c.type==='spcurve'&&c.surface.fitted&&r.error>tol)for(const pc of e.pcurves||[]){let k=pc.curve;if(k.type==='trimmed')k=k.basis;
    if(k.type!=='spcurve'||blendish(k.surface))continue;
    try{const r2=Fit.edgeCurve(e,k,p0,p1,fo);if(r2.error<r.error){r=r2;fin=pc.face;}}catch(x){}}
  out.edges[eid]={curve:r.curve,t0:r.t0,t1:r.t1,error:r.error,fromFin:fin,seconds:(Date.now()-t)/1000,v:e.v,p0,p1,face:fid};
  console.log(`edge ${eid}: fit ${out.edges[eid].seconds}s, reported error ${r.error}${fin?' (from the fin on face '+fin+')':''}`);
}
fs.writeFileSync(OUT,JSON.stringify(out));
