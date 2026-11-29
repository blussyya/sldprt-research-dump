// Fit a list of blend faces with one converter tree and print the reported error, the fitted
// surface (saved) and the time, so two trees can be compared face by face.
//   R=<tree> PART=<file> node compare-trees.js <out.json> <faceId>...
const R=process.env.R,L=require('./load')(R),Fit=require(R+'/src/brep/fit'),fs=require('fs');
const out={};
for(const id of process.argv.slice(3).map(Number)){const f=L.face(id),t=Date.now();
  try{const r=Fit.blendSurface(f.surface,f,L.N,{tolerance:1e-8});out[id]={error:r.error,surface:r.surface,secs:(Date.now()-t)/1000};}
  catch(e){out[id]={failed:e.message,secs:(Date.now()-t)/1000};}
  console.log(id,out[id].failed?'FAILED '+out[id].failed:out[id].error,out[id].secs);fs.writeFileSync(process.argv[2],JSON.stringify(out));}
