// Edge geometry of the three faces: basis curve types and the blend-bound boundaries.
const R=process.env.R||'/home/user/solidworks-converters';
const fs=require('fs');
const F='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const N=require(R+'/src/brep/native').build(require(R+'/src').readBrep(fs.readFileSync(F)).parsed);
for(const id of [2664,13194,13093]){const f=N.faces.find(f=>f.id===id);console.log('FACE',id,'blend node',f.surface.node);
  for(const l of f.loops)for(const co of l.coedges){const e=N.edges.get(co.edge);let c=e.curve;const b=c.type==='trimmed'?c.basis:c;
    let s='  edge '+e.id+' '+c.type+' basis '+b.type+' node '+b.node;
    if(b.type==='intersection')s+=' surfaces '+b.surfaces.map(q=>q.type+(q.type==='blendBound'?'(boundary '+q.boundary+' of blend '+q.blend.node+')':'')+' '+q.node).join(' x ')+' chart '+b.chart.length+' start '+(b.start&&b.start.type)+' end '+(b.end&&b.end.type);
    console.log(s,'tol',e.tolerance,'pcurves',e.pcurves.map(p=>p.face+':'+p.curve.type).join(','));}}
