// EXP-123: a blend face's spine fit alone (spineOf): time and reported error. CONV picks the converter.
// usage: node spineerr.js <part> <face id>...
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed);
for(const id of process.argv.slice(3)){const f=M.faces.find(x=>x.id===+id),t0=Date.now(),sp=F.spineOf(f.surface,1e-8);
  console.log(`${R}: face ${id} spine ${((Date.now()-t0)/1000).toFixed(1)} s, error ${sp.error.toExponential(3)}, ${sp.curve.ctrl.length} control points`);}
