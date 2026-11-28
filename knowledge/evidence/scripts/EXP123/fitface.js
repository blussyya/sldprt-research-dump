// EXP-123: fit one blend face (Fit.blendSurface) and print the time, the reported error and the
// spine's error. CONV picks the converter. usage: node fitface.js <part> <face id>
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed),f=M.faces.find(x=>x.id===+process.argv[3]),t0=Date.now();
const r=F.blendSurface(f.surface,f,M,{tolerance:1e-8}),sp=F.spineOf(f.surface,1e-8);
console.log(`${R}: face ${f.id} ${((Date.now()-t0)/1000).toFixed(1)} s, error ${r.error.toExponential(3)}, spine error ${sp.error.toExponential(3)}, spine range ${r.uRange.map(t=>t.toFixed(6)).join('..')}, ${r.surface.ctrl.length} sections`);
