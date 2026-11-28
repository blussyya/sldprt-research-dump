// Online sample sweep (native models only, no resolve). For every edge whose curve is a trimmed
// SP_CURVE with two distinct vertices, per end:
//   main's foot (curveProject as spcurveEdge on 31a5f28 calls it), the seeded copy's foot (taken from
//   the copy's own spcurveEdge by intercepting its two curveProject calls), and the file's trim end.
// Writes one JSON line per edge to sweep.out.jsonl.
const fs=require('fs'),path=require('path');
const MAIN='/home/user/solidworks-converters',SEED='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed';
const S=require(MAIN+'/src'),N=require(MAIN+'/src/brep/native'),G=require(MAIN+'/src/geom/eval');
const SS=require(SEED+'/src'),SN=require(SEED+'/src/brep/native'),SG=require(SEED+'/src/geom/eval'),SF=require(SEED+'/src/brep/fit');
const root='/home/user/sldprt-research-dump/test files online';
const files=[];for(const y of fs.readdirSync(root).sort()){const d=path.join(root,y);if(!fs.statSync(d).isDirectory())continue;
  for(const f of fs.readdirSync(d).sort())if(/\.sldprt$/i.test(f))files.push(path.join(d,f));}
const out=fs.createWriteStream(path.join(__dirname,'sweep.out.jsonl'));
// intercept the seeded copy's projections
const realProject=SG.curveProject;let calls=null;
SG.curveProject=function(c,p,seed){const r=realProject(c,p,seed);if(calls){calls.push({t:r.t,d:r.d,seed});if(calls.length===2)throw {intercepted:true};}return r;};
const blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
const arc=(c,x,y)=>{if(Math.abs(x-y)<1e-14)return 0;const n=1000;let L=0,prev=G.curvePoint(c,x);for(let i=1;i<=n;i++){const q=G.curvePoint(c,x+(y-x)*i/n);L+=G.dist(prev,q);prev=q;}return L;};
let stat={files:0,loadFail:0,edges:0,skipped:{}};
const t00=Date.now();
for(const file of files){
  let M,MS;
  try{const buf=fs.readFileSync(file);M=N.build(S.readBrep(buf).parsed);MS=SN.build(SS.readBrep(buf).parsed);}catch(err){stat.loadFail++;out.write(JSON.stringify({file:path.basename(file),loadError:String(err.message||err).slice(0,120)})+'\n');continue;}
  stat.files++;
  for(const e of M.edges.values()){
    const c=e.curve;if(c.type!=='trimmed'||c.basis.type!=='spcurve')continue;
    if(!e.v||e.v[0]===null||e.v[1]===null||e.v[0]===e.v[1])continue;
    stat.edges++;
    const b=c.basis,rec={file:path.basename(file),edge:e.id,surface:b.surface.type+(b.surface.type==='offset'?':'+b.surface.basis.type:''),etol:e.tolerance,sameSense:e.sameSense,basisSense:c.basisSense,trim:[c.t0,c.t1]};
    if(blendish(b.surface)){stat.skipped[rec.surface]=(stat.skipped[rec.surface]||0)+1;rec.skipped='blend surface: converter projects onto its fitted copy (needs resolve)';out.write(JSON.stringify(rec)+'\n');continue;}
    const V=e.v.map(id=>M.vertices.get(id));
    // which trim end goes with which vertex: by the stored point_1 / point_2 (no evaluation), and by sense
    const dA=G.dist(c.p0,V[0].p)+G.dist(c.p1,V[1].p),dB=G.dist(c.p0,V[1].p)+G.dist(c.p1,V[0].p);
    const byPoints=dA<=dB?[c.t0,c.t1]:[c.t1,c.t0],bySense=e.sameSense?[c.t0,c.t1]:[c.t1,c.t0];
    rec.matchAgree=byPoints[0]===bySense[0]&&byPoints[1]===bySense[1];
    rec.ends=[];
    try{
      // the seeded copy: run its spcurveEdge on its own model's edge until the two projections are done
      const es=MS.edges.get(e.id),bs=es.curve.basis,VS=es.v.map(id=>MS.vertices.get(id));
      calls=[];try{SF.edgeCurve(es,bs,VS[0].p,VS[1].p,{tolerance:1e-8,vertexTolerance:VS.map(v=>v.tolerance)});}catch(x){if(!x||!x.intercepted)throw x;}
      const seeded=calls;calls=null;
      for(let i=0;i<2;i++){
        const p=V[i].p,m=G.curveProject(b,p),tt=byPoints[i],dt=G.dist(G.curvePoint(b,tt),p);
        const sd=seeded[i]||{};
        rec.ends.push({vertex:e.v[i],vtol:V[i].tolerance,tMain:m.t,dMain:m.d,tTrim:tt,dTrim:dt,tSeed:sd.t,dSeed:sd.d,seedArg:sd.seed,
          arcMain:arc(b,m.t,tt),chordMain:G.dist(G.curvePoint(b,m.t),G.curvePoint(b,tt)),arcSeed:sd.t===undefined?null:arc(b,sd.t,tt),chordSeed:sd.t===undefined?null:G.dist(G.curvePoint(b,sd.t),G.curvePoint(b,tt))});
      }
    }catch(err){calls=null;rec.error=String(err.message||err).slice(0,160);}
    out.write(JSON.stringify(rec)+'\n');
  }
}
out.end();
console.log(JSON.stringify(stat),'seconds',(Date.now()-t00)/1000);
