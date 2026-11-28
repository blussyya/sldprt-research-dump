// Load f666f342 and list blend surfaces, their faces, and B-surface 15500.
const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
let t=Date.now();
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
console.log('load ms',Date.now()-t,'faces',M.faces.length,'edges',M.edges.size,'vertices',M.vertices.size);
const facesOn=new Map();for(const f of M.faces){if(!facesOn.has(f.surface))facesOn.set(f.surface,[]);facesOn.get(f.surface).push(f);}
const types={};for(const f of M.faces){types[f.surface.type]=(types[f.surface.type]||0)+1;}
console.log('face surface types',types);
let nb=0,multi=[];
for(const [s,fs2] of facesOn){if(s.type!=='blend')continue;nb++;if(fs2.length>1)multi.push([s.node,fs2.map(f=>f.id)]);}
console.log('blend surfaces',nb,'with >1 face',multi.length,JSON.stringify(multi));
const f0=M.faces[0];console.log('face keys',Object.keys(f0),'surface keys',Object.keys(f0.surface));
const b=[...facesOn.keys()].find(s=>s.type==='blend');console.log('blend keys',Object.keys(b),'range',b.range,'blendType',b.blendType,'spine',b.spine.type,b.spine.type==='trimmed'?b.spine.basis.type:'');
const e0=[...M.edges.values()][0];console.log('edge keys',Object.keys(e0));
