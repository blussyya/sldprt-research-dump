// Fit blend faces with a given converter checkout and save the fitted surfaces as JSON.
// usage: node runfit.js <converter root> <part> <out dir> <tag> <faceId...>
const fs=require('fs');const [R,part,outDir,tag,...ids]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const Fit=require(R+'/src/brep/fit');
for(const id of ids.map(Number)){const f=N.faces.find(x=>x.id===id),b=f.surface;const t=Date.now();
  let res,err=null;try{res=Fit.blendSurface(b,f,N,{tolerance:1e-8});}catch(e){err=e.message;}
  const sp=Fit.spineOf(b,1e-8);
  const s=res&&res.surface;
  const o={face:id,tag,err,secs:(Date.now()-t)/1000,error:res&&res.error,uRange:res&&res.uRange,spineFitError:sp.error,
    surface:s&&{du:s.du,dv:s.dv,ku:s.ku,kv:s.kv,ctrl:s.ctrl,weights:s.weights,radius:s.radius},spine:sp.curve};
  fs.writeFileSync(`${outDir}/fit-${tag}-${id}.json`,JSON.stringify(o));
  console.log(tag,id,'error',o.error,'spineFitError',o.spineFitError,'uRange',o.uRange,'nu',s&&s.ctrl.length,'secs',o.secs,err||'');}
