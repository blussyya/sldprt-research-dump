// EXP-124: check each fin's sameSense against its geometry. A fin's curve is a trimmed curve, evaluated
// in its basis's parameter; sameSense true should mean that parameter increases from the edge's start
// vertex to its end vertex. Both vertices are projected onto the fin's curve (within its trim); an edge
// whose vertices project less than 1e-9 apart in parameter, or more than 1e-6 m off, or a closed or
// periodic one, is left out. CONV picks the converter. Prints counts per part and in all.
// usage: node finsense-geom.js <parts...>
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs'),path=require('path');
const all={right:0,wrong:0,skipped:0,wrongMinus:0,wrongPlus:0};
for(const file of process.argv.slice(2)){let M;try{M=N.build(S.readBrep(fs.readFileSync(file)).parsed);}catch(err){continue;}
  const c={right:0,wrong:0,skipped:0};
  for(const e of M.edges.values()){if(!e.v||e.v[0]===null||e.v[1]===null||e.v[0]===e.v[1]){c.skipped+=(e.pcurves||[]).length;continue;}
    const a=M.vertices.get(e.v[0]).p,b=M.vertices.get(e.v[1]).p;
    for(const pc of e.pcurves||[]){const k=pc.curve;
      if(k.type!=='trimmed'||(k.basis.type==='circle'||k.basis.type==='ellipse')){c.skipped++;continue;}
      let pa,pb;try{pa=G.curveProject(k,a,k.t0);pb=G.curveProject(k,b,k.t1);}catch(err){c.skipped++;continue;}
      if(pa.d>1e-6||pb.d>1e-6||Math.abs(pb.t-pa.t)<1e-9){c.skipped++;continue;}
      const geom=pb.t>pa.t;if(geom===pc.sameSense)c.right++;else{c.wrong++;if((k.basisSense||1)<0)all.wrongMinus++;else all.wrongPlus++;}}}
  for(const x in c)all[x]+=c[x];
  if(c.wrong)console.log(path.basename(file).slice(0,50).padEnd(52),JSON.stringify(c));}
console.log('all',JSON.stringify(all),'conv',R);
