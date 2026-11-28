// EXP-123 (NQ-077): what a blend face is made of: radius, type, supports (nested), spine and its
// chart, limits, and the face's boundary edges. Reads only; no fit. CONV picks the converter.
// usage: node blend.js <part> <face id>...
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed);
const base=k=>k&&k.type==='trimmed'?k.basis:k;
const desc=(s,depth=0)=>{if(!s)return '-';const pad=' '.repeat(depth*2);let o=s.type+(s.node||'');
  if(s.type==='offset')o+=` d ${s.d} of ${desc(s.basis,depth)}`;
  if(s.type==='blend'||s.type==='blendBound'){const sp=base(s.spine);o+=` type ${s.blendType} range ${JSON.stringify(s.range)} spine ${sp?sp.type+(sp.node||''):'-'}${sp&&sp.chart?' chart '+sp.chart.length:''} start ${s.start&&s.start.type} end ${s.end&&s.end.type}`;
    if(s.supports)o+='\n'+s.supports.map((q,i)=>`${pad}  support ${i}: ${desc(q,depth+1)}`).join('\n');
    if(sp&&sp.surfaces)o+='\n'+pad+'  spine on: '+sp.surfaces.map(q=>desc(q,depth+1)).join(' x ');}
  if(s.type==='bspline')o+=` ${s.du}x${s.dv}, ${s.ctrl.length}x${s.ctrl[0].length}`;
  return o;};
for(const fid of process.argv.slice(3).map(Number)){const f=M.faces.find(x=>x.id===fid);
  console.log(`face ${fid}: ${desc(f.surface)}`);
  console.log(`  keys of the blend: ${Object.keys(f.surface).join(', ')}`);
  for(const l of f.loops)console.log('  loop: '+l.coedges.map(co=>{const e=M.edges.get(co.edge),c=base(e.curve);return `${e.id} ${c?c.type:'-'}${c&&c.type==='spcurve'?'('+c.surface.type+(c.surface.node||'')+')':''}`;}).join('; '));
  const sharing=M.faces.filter(g=>g.surface===f.surface).map(g=>g.id);console.log(`  faces on this surface: ${sharing.join(', ')}`);}
