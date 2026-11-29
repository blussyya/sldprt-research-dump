// Which edges could the claim-4 change touch: SP_CURVE edges whose curve lies on a rolling-ball blend
// (they go through reanchor when the plain fit misses), with the 2D curve's v range (a contact edge
// has v constant at 0 or 1 in Parasolid's blend parameters... as the converter reads them).
const fs=require('fs'),R='/home/user/solidworks-converters',read=require(R+'/src').readBrep,build=require(R+'/src/brep/native').build,CG=require(R+'/src/geom/eval');
const files=process.argv.slice(2);let total=0;
for(const F of files){let N;try{N=build(read(fs.readFileSync(F)).parsed);}catch(e){continue;}
  const out=[];
  for(const e of N.edges.values()){let c=e.curve;if(c.type==='trimmed')c=c.basis;if(c.type!=='spcurve'||c.surface.type!=='blend')continue;
    const [a,z]=CG.curveRange(c.c2);let vmin=Infinity,vmax=-Infinity,umin=Infinity,umax=-Infinity;for(let i=0;i<=24;i++){const q=CG.bsplineCurve(c.c2,a+(z-a)*i/24).p;vmin=Math.min(vmin,q[1]);vmax=Math.max(vmax,q[1]);umin=Math.min(umin,q[0]);umax=Math.max(umax,q[0]);}
    const faces=N.faces.filter(f=>f.loops.some(l=>l.coedges.some(k=>k.edge===e.id)));
    out.push({id:e.id,blend:c.surface.node,v:[vmin,vmax],uSpan:umax-umin,faces:faces.map(f=>f.id+':'+f.surface.type),radius:c.surface.range});}
  total+=out.length;if(out.length)console.log(F.split('/').pop(),out.length,'SP_CURVE edges on blends');
  if(process.env.V)for(const o of out)console.log('  edge',o.id,'blend',o.blend,'r',o.radius,'v',o.v.map(x=>x.toFixed(4)).join('..'),'uSpan',o.uSpan.toExponential(2),'faces',o.faces.join(' '));}
console.log('total',total);
