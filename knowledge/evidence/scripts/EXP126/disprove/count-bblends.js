// Blend faces whose supports include a B-surface or an offset of one: where the ddbfd8f foot changes
// (plain B-surface foot) can act. Per part counts.
const fs=require('fs'),R='/home/user/solidworks-converters',read=require(R+'/src').readBrep,build=require(R+'/src/brep/native').build;
const files=fs.readFileSync(process.argv[2],'utf8').split('\n').filter(Boolean);
const isB=s=>s.type==='bspline'||(s.type==='offset'&&isB(s.basis))||(s.type==='blend'&&s.surfaces.some(isB));
for(const F of files){let N;try{N=build(read(fs.readFileSync(F)).parsed);}catch(e){continue;}
  const bl=N.faces.filter(f=>f.surface.type==='blend'&&Math.abs(f.surface.range[0])>0),bb=bl.filter(f=>f.surface.surfaces.some(isB));
  if(bb.length)console.log(bb.length,'of',bl.length,'blend faces on B-surface supports:',F.split('/').slice(-2).join('/'),bb.slice(0,12).map(f=>f.id).join(','));}
