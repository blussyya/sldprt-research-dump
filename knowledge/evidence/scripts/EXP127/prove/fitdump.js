// Fit one blend face with a given converter checkout and save the fitted surface, its reported
// error and the converter's fitted spine as JSON. Usage: node fitdump.js <repo> <faceId> <out.json>
const [,,R,FACE,OUT]=process.argv;
const fs=require('fs'),cp=require('child_process');
const F='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const head=cp.execSync('git -C '+JSON.stringify(R)+' rev-parse --short HEAD').toString().trim();
const dirty=cp.execSync('git -C '+JSON.stringify(R)+' status --short src').toString().trim();
const N=require(R+'/src/brep/native').build(require(R+'/src').readBrep(fs.readFileSync(F)).parsed);
const FIT=require(R+'/src/brep/fit');
const face=N.faces.find(f=>f.id===+FACE),b=face.surface;
const t=Date.now();
const res=FIT.blendSurface(b,face,N,{tolerance:1e-8});
const sp=FIT.spineOf(b,1e-8);
const s=res.surface;
const out={repo:R,head,dirty,face:+FACE,seconds:(Date.now()-t)/1000,error:res.error,uRange:res.uRange,
  surface:{du:s.du,dv:s.dv,ku:s.ku,kv:s.kv,ctrl:s.ctrl,weights:s.weights,radius:s.radius},
  spine:{error:sp.error,curve:sp.curve}};
fs.writeFileSync(OUT,JSON.stringify(out));
console.log(JSON.stringify({head,dirty,face:+FACE,seconds:out.seconds,error:res.error,uRange:res.uRange,nu:s.ctrl.length,nv:s.ctrl[0].length,spineErr:sp.error,spineType:sp.curve.type,spineN:sp.curve.ctrl&&sp.curve.ctrl.length}));
