// Print the geometry behind faces 2664, 13194, 13171, 13093 and edges 1371, 11196, 11197, 11180.
const R=process.env.R||'/home/user/solidworks-converters';
const fs=require('fs');
const F='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const t0=Date.now();
const parsed=require(R+'/src').readBrep(fs.readFileSync(F)).parsed;
const N=require(R+'/src/brep/native').build(parsed);
console.log('parsed+built in',(Date.now()-t0)/1000,'s; faces',N.faces.length,'edges',N.edges.size);
const desc=(s,d=0)=>{if(!s)return 'null';const pad='  '.repeat(d);
  if(s.type==='bspline')return `bspline${s.node} du${s.du} dv${s.dv} ${s.ctrl.length}x${s.ctrl[0].length} u[${s.ku[s.du]},${s.ku[s.ctrl.length]}] v[${s.kv[s.dv]},${s.kv[s.ctrl[0].length]}] rational=${!!s.weights} sense=${s.sense} closed=${s.uClosed}/${s.vClosed} per=${s.uPeriodic}/${s.vPeriodic}`;
  if(s.type==='offset')return `offset${s.node} d=${s.d} sense=${s.sense} of ${desc(s.basis,d+1)}`;
  if(s.type==='blend')return `blend${s.node} type=${s.blendType} range=${s.range} senses=${s.senses} start=${s.start&&s.start.type} end=${s.end&&s.end.type}\n${pad}  S0: ${desc(s.surfaces[0],d+1)}\n${pad}  S1: ${desc(s.surfaces[1],d+1)}\n${pad}  spine: ${cdesc(s.spine,d+1)}`;
  return s.type+(s.node||'');};
const cdesc=(c,d=0)=>{const pad='  '.repeat(d);if(c.type==='trimmed')return 'trimmed of '+cdesc(c.basis,d);
  if(c.type==='intersection')return `intersection${c.node} chart=${c.chart.length} start=${c.start&&c.start.type} end=${c.end&&c.end.type} chordal=${c.chordalError}\n${pad}  A: ${desc(c.surfaces[0],d+1)}\n${pad}  B: ${desc(c.surfaces[1],d+1)}`;
  if(c.type==='spcurve')return `spcurve${c.node} on ${c.surface.type}${c.surface.node} c2 deg${c.c2.degree} n${c.c2.ctrl.length}`;
  return c.type+(c.node||'');};
for(const id of [2664,13194,13171,13093]){const f=N.faces.find(x=>x.id===id);
  console.log('\nFACE',id,'sameSense',f.sameSense,'loops',f.loops.length,'edges',f.loops.map(l=>l.coedges.map(c=>c.edge).join(',')).join(' | '));
  console.log(desc(f.surface));}
for(const id of [1371,11196,11197,11180]){const e=N.edges.get(id);
  console.log('\nEDGE',id,'v',e.v,'tol',e.tolerance,'sameSense',e.sameSense,'tolerant',e.tolerant);
  console.log(' curve:',cdesc(e.curve,1));
  for(const pc of e.pcurves)console.log(' pcurve face',pc.face,cdesc(pc.curve,1));
  if(e.v)for(const v of e.v){const V=N.vertices.get(v);console.log(' vertex',v,V.p,'tol',V.tolerance);}
  console.log(' faces:',N.faces.filter(f=>f.loops.some(l=>l.coedges.some(c=>c.edge===id))).map(f=>f.id+':'+f.surface.type+f.surface.node));
}
