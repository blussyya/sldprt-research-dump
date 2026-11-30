// Print the blend data of faces 2664, 13194, 13093 on f666f342_head_face: supports, radius, spine, limits.
const R=process.env.R||'/home/user/solidworks-converters';
const fs=require('fs');
const F='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const parsed=require(R+'/src').readBrep(fs.readFileSync(F)).parsed;
const N=require(R+'/src/brep/native').build(parsed);
const desc=(s,d=0)=>{if(!s)return 'null';const pad=' '.repeat(d);
  let o=pad+s.type+' node '+s.node+' sense '+s.sense;
  if(s.type==='bspline')o+=` du ${s.du} dv ${s.dv} nu ${s.ctrl.length} nv ${s.ctrl[0].length} rational ${!!s.weights} ku [${s.ku[0]},${s.ku[s.ku.length-1]}] kv [${s.kv[0]},${s.kv[s.kv.length-1]}]`;
  if(s.type==='offset')o+=` d ${s.d}\n`+desc(s.basis,d+2);
  if(s.type==='blend'){o+=` blendType ${s.blendType} range ${JSON.stringify(s.range)} senses ${JSON.stringify(s.senses)} start ${JSON.stringify(s.start&&{type:s.start.type,p:s.start.p})} end ${JSON.stringify(s.end&&{type:s.end.type,p:s.end.p})}`;
    o+='\n'+pad+'  spine: '+s.spine.type+' node '+s.spine.node+(s.spine.type==='intersection'?` chart ${s.spine.chart.length} pts chordalError ${s.spine.chordalError} start ${JSON.stringify(s.spine.start)} end ${JSON.stringify(s.spine.end)}`:'')+(s.spine.type==='trimmed'?' basis '+s.spine.basis.type:'');
    if(s.spine.type==='intersection')for(const q of s.spine.surfaces)o+='\n'+desc(q,d+4);
    if(d<6)for(const q of s.surfaces)o+='\n'+desc(q,d+2);}
  return o;};
for(const id of [2664,13194,13093]){const f=N.faces.find(f=>f.id===id);
  console.log('FACE',id,'sameSense',f.sameSense,'loops',f.loops.length,'edges',f.loops.map(l=>l.coedges.map(c=>c.edge).join(',')).join(' | '));
  console.log(desc(f.surface));
  for(const l of f.loops)for(const co of l.coedges){const e=N.edges.get(co.edge);let c=e.curve;
    console.log('  edge',e.id,c.type,c.type==='intersection'?c.surfaces.map(s=>s.type+(s.boundary!==undefined?':'+s.boundary:'')+' '+s.node).join(' x '):'', 'v',JSON.stringify(e.v&&e.v.map(v=>N.vertices.get(v).p)));}
}
