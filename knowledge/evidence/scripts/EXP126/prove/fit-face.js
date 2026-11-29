// Fit one blend face with a converter copy (fit.blendSurface, as procedural.resolve calls it) and
// dump the result for measure-face.js: the fitted surface, the converter's fitted spine, its
// reported errors, and the converter's own contact points at 41 spine stations.
// usage: node fit-face.js <converter root> <face id> <out.json>
'use strict';
const fs=require('fs');
const [R,FID,OUT]=[process.argv[2],+process.argv[3],process.argv[4]];
const PART='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const parsed=require(R+'/src').readBrep(fs.readFileSync(PART)).parsed;
const N=require(R+'/src/brep/native').build(parsed);
const Fit=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval');
const face=N.faces.find(f=>f.id===FID),b=face.surface;
let t=Date.now();
const SP=Fit.spineOf(b,1e-8);const tSpine=(Date.now()-t)/1000;
t=Date.now();
const r=Fit.blendSurface(b,face,N,{tolerance:1e-8});const tFit=(Date.now()-t)/1000;
const s=r.surface,[t0,t1]=r.uRange;
const contacts=[];const cache=new Map();
for(let k=0;k<=40;k++){const tt=t0+(t1-t0)*k/40,c=G.curvePoint(SP.curve,tt);
  let p0=null,p1=null;try{p0=Fit.contact(b,0,c,cache);}catch(e){}try{p1=Fit.contact(b,1,c,cache);}catch(e){}
  contacts.push({t:tt,c,p0,p1});}
const out={root:R,face:FID,seconds:{spine:tSpine,fit:tFit},error:r.error,spineError:SP.error,uRange:r.uRange,
  surface:{du:s.du,dv:s.dv,ctrl:s.ctrl,weights:s.weights,ku:s.ku,kv:s.kv},spine:SP.curve,contacts};
fs.writeFileSync(OUT,JSON.stringify(out));
console.log(`face ${FID} with ${R}: spine fit ${tSpine}s (error ${SP.error}), surface fit ${tFit}s, reported error ${r.error}, uRange ${r.uRange}, ${s.ctrl.length}x${s.ctrl[0].length} ctrl`);
