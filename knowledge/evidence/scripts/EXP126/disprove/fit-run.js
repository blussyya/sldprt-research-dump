// Fit blend faces and edges with one converter tree, the way src/brep/procedural.js resolve does
// for them, and save the fitted geometry to JSON for the independent measurements.
//   R=<converter tree> node fit-run.js <out.json> face:2664 edge:1371 ...
const R=process.env.R||'/home/user/solidworks-converters';
const L=require('./load')(R),N=L.N,Fit=require(R+'/src/brep/fit');
const out={tree:R,faces:{},edges:{}};
const tol=1e-8,faceOf=new Map(N.faces.map(f=>[f.id,f]));
const facesOn=new Map();for(const f of N.faces){if(!facesOn.has(f.surface))facesOn.set(f.surface,[]);facesOn.get(f.surface).push(f);}
const fittedFace=new Map();
function fitFace(id){if(fittedFace.has(id))return fittedFace.get(id);const f=L.face(id),t=Date.now();
  const r=Fit.blendSurface(f.surface,f,N,{tolerance:tol});const sp=Fit.spineOf(f.surface,tol);
  const o={surface:r.surface,error:r.error,uRange:r.uRange,spine:sp.curve,spineError:sp.error,secs:(Date.now()-t)/1000};
  fittedFace.set(id,o);return o;}
const blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
function fitEdge(id){const e=N.edges.get(id),t=Date.now();let c=e.curve;if(c.type==='trimmed')c=c.basis;
  const p0=N.vertices.get(e.v[0]).p,p1=N.vertices.get(e.v[1]).p;
  const fo={tolerance:tol,faceOf,vertexTolerance:e.v.map(v=>N.vertices.get(v).tolerance||0)};
  let face=null;
  if(c.type==='spcurve'&&c.surface.type==='blend'){const f=N.faces.find(x=>x.surface===c.surface&&x.loops.some(l=>l.coedges.some(k=>k.edge===id)));face=f.id;
    c={...c,surface:fitFace(f.id).surface};}
  let r=Fit.edgeCurve(e,c,p0,p1,fo),fromFin=null,first=r.error;
  if(c.type==='spcurve'&&c.surface.fitted&&r.error>tol)for(const pc of e.pcurves||[]){let k=pc.curve;if(k.type==='trimmed')k=k.basis;
    if(k.type!=='spcurve'||blendish(k.surface))continue;
    try{const r2=Fit.edgeCurve(e,k,p0,p1,fo);if(r2.error<r.error){r=r2;fromFin=pc.face;}}catch(x){}}
  return {curve:r.curve,t0:r.t0,t1:r.t1,error:r.error,firstError:first,fromFin,onFace:face,secs:(Date.now()-t)/1000};}
for(const job of process.argv.slice(3)){const [k,v]=job.split(':'),id=+v;
  try{if(k==='face')out.faces[id]=fitFace(id);else out.edges[id]=fitEdge(id);
    const o=k==='face'?out.faces[id]:out.edges[id];console.log(job,'reported error',o.error,'secs',o.secs,o.fromFin?'fromFin '+o.fromFin:'',k==='face'?'spine error '+o.spineError:'');}
  catch(err){console.log(job,'FAILED',err.message);(k==='face'?out.faces:out.edges)[id]={failed:err.message};}
  require('fs').writeFileSync(process.argv[2],JSON.stringify(out));}
