// List every rolling-ball blend face in a part: radius, support types, spine type and limits.
// usage: node listblends.js <converter root> <part>
const fs=require('fs');const R=process.argv[2],part=process.argv[3];
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const t=s=>s.type==='offset'?'off('+t(s.basis)+')':s.type==='blend'?'blend'+(Math.abs(s.range[0])<1e-12?'0':''):s.type;
let n=0;for(const f of N.faces){const b=f.surface;if(b.type!=='blend')continue;n++;
  let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
  console.log(f.id,b.blendType,b.range.join('/'),b.surfaces.map(t).join(' + '),'spine',sp.type,(sp.start?sp.start.type:'-')+(sp.end?sp.end.type:'-'),'edges',f.loops.reduce((a,l)=>a+l.coedges.length,0));}
console.log('blend faces',n,'of',N.faces.length);
