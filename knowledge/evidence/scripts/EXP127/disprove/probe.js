// Print the blend data of the faces under test: supports, spine, range, limits, face edges.
// usage: node probe.js <converter root> <part> <faceId...>
const fs=require('fs');const R=process.argv[2],part=process.argv[3],ids=process.argv.slice(4).map(Number);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const desc=s=>{if(!s)return 'null';let o=s.type+'#'+s.node+(s.sense<0?'(-)':'');
  if(s.type==='bspline')o+=` du${s.du} dv${s.dv} n${s.ctrl.length}x${s.ctrl[0].length} ku[${s.ku[0]},${s.ku[s.ku.length-1]}] kv[${s.kv[0]},${s.kv[s.kv.length-1]}] rat${!!s.weights}`;
  if(s.type==='offset')o+=` d=${s.d} basis=`+desc(s.basis);
  if(s.type==='blend')o+=` range=${JSON.stringify(s.range)} senses=${s.senses} sup=[${s.surfaces.map(desc).join(' | ')}]`;
  return o;};
for(const id of ids){const f=N.faces.find(x=>x.id===id);const b=f.surface;
  console.log('face',id,'sameSense',f.sameSense,'surface',b.type,b.node,'blendType',b.blendType,'range',b.range,'senses',b.senses,'spineSense',b.spineSense);
  b.surfaces.forEach((s,i)=>console.log(' support',i,desc(s)));
  const sp=b.spine;console.log(' spine',sp.type,sp.node,sp.type==='trimmed'?'basis '+sp.basis.type+' t'+sp.t0+'..'+sp.t1:'');
  const c=sp.type==='trimmed'?sp.basis:sp;
  if(c.type==='intersection'){c.surfaces.forEach((s,i)=>console.log('  spine surf',i,desc(s)));console.log('  chart n',c.chart.length,'start',JSON.stringify(c.start),'end',JSON.stringify(c.end));}
  console.log(' blend start',JSON.stringify(b.start),'end',JSON.stringify(b.end));
  for(const l of f.loops)for(const co of l.coedges){const e=N.edges.get(co.edge);let cc=e.curve;if(cc.type==='trimmed')cc=cc.basis;
    let extra='';if(cc.type==='intersection')extra=cc.surfaces.map(s=>s.type+'#'+s.node+(s.type==='blendBound'?'b'+s.boundary:'')).join(' x ');
    if(cc.type==='spcurve')extra='on '+cc.surface.type+'#'+cc.surface.node;
    console.log('  edge',e.id,cc.type,extra,'v',e.v&&e.v.map(v=>v+':'+N.vertices.get(v).p.map(x=>x.toFixed(6)).join(',')+' tol'+N.vertices.get(v).tolerance),'etol',e.tolerance);}
}
