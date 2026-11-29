// Print what the B-rep holds for the faces and edges in the claims (no fitting).
// usage: node explore.js <converter root>
'use strict';
const fs=require('fs');
const R=process.argv[2]||'/home/user/solidworks-converters';
const PART='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const t0=Date.now();
const parsed=require(R+'/src').readBrep(fs.readFileSync(PART)).parsed;
const N=require(R+'/src/brep/native').build(parsed);
console.log('read+build',((Date.now()-t0)/1000).toFixed(1),'s; faces',N.faces.length,'edges',N.edges.size);
const desc=(s,depth=0)=>{if(!s)return 'null';const pad=' '.repeat(depth*2);
  switch(s.type){
    case 'bspline':return `bspline#${s.node} sense${s.sense} deg ${s.du}x${s.dv} ctrl ${s.ctrl.length}x${s.ctrl[0].length} rational ${!!s.weights} u[${s.ku[s.du]},${s.ku[s.ctrl.length]}] v[${s.kv[s.dv]},${s.kv[s.ctrl[0].length]}] closed ${s.uClosed},${s.vClosed} per ${s.uPeriodic},${s.vPeriodic}`;
    case 'offset':return `offset#${s.node} sense${s.sense} d=${s.d} of ${desc(s.basis,depth+1)}`;
    case 'blend':return `blend#${s.node} sense${s.sense} type ${s.blendType} range ${s.range} senses ${s.senses} spineSense ${s.spineSense}\n${pad}  S0: ${desc(s.surfaces[0],depth+1)}\n${pad}  S1: ${desc(s.surfaces[1],depth+1)}\n${pad}  spine: ${descC(s.spine,depth+1)}\n${pad}  start ${JSON.stringify(s.start)} end ${JSON.stringify(s.end)}`;
    case 'blendBound':return `blendBound#${s.node} boundary ${s.boundary} of blend#${s.blend.node}`;
    default:return `${s.type}#${s.node} sense${s.sense} ${JSON.stringify(s,(k,v)=>k==='node'?undefined:v).slice(0,200)}`;
  }};
const descC=(c,depth=0)=>{if(!c)return 'null';const pad=' '.repeat(depth*2);
  switch(c.type){
    case 'intersection':return `intersection#${c.node} chart ${c.chart.length} pts, chordalError ${c.chordalError}, start ${JSON.stringify(c.start)}, end ${JSON.stringify(c.end)}\n${pad}  A: ${desc(c.surfaces[0],depth+1)}\n${pad}  B: ${desc(c.surfaces[1],depth+1)}`;
    case 'spcurve':return `spcurve#${c.node} tol ${c.tolerance} c2 deg ${c.c2.degree} n ${c.c2.ctrl.length} on ${desc(c.surface,depth+1)}`;
    case 'trimmed':return `trimmed#${c.node} [${c.t0},${c.t1}] basisSense ${c.basisSense} of ${descC(c.basis,depth+1)}`;
    default:return `${c.type}#${c.node}`;
  }};
const faceIds=[2664,13194,13171,13093];
for(const id of faceIds){const f=N.faces.find(x=>x.id===id);
  console.log('\n=== face',id,'sameSense',f.sameSense,'surface:',desc(f.surface));
  for(const l of f.loops)for(const co of l.coedges){const e=N.edges.get(co.edge);
    console.log(`  edge ${e.id} sense ${co.sense} v ${JSON.stringify(e.v)} tol ${e.tolerance} tolerant ${e.tolerant} curve: ${e.curve.type}#${e.curve.node}${e.curve.type==='intersection'?' surfs '+e.curve.surfaces.map(s=>s.type+'#'+s.node).join(','):''}${e.curve.type==='spcurve'?' on '+e.curve.surface.type+'#'+e.curve.surface.node:''}${e.curve.type==='trimmed'?' basis '+e.curve.basis.type+'#'+e.curve.basis.node+(e.curve.basis.surface?' on '+e.curve.basis.surface.type+'#'+e.curve.basis.surface.node:''):''}`);
    console.log('     pcurves',e.pcurves.map(p=>`face ${p.face} ${p.curve.type}#${p.curve.node}`).join('; '));}}
for(const id of [1371,11196,11197,11180]){const e=N.edges.get(id);
  console.log('\n=== edge',id,'v',e.v,'vertex pts',e.v&&e.v.map(v=>JSON.stringify(N.vertices.get(v))),'\n  curve',descC(e.curve));
  const faces=N.faces.filter(f=>f.loops.some(l=>l.coedges.some(c=>c.edge===id))).map(f=>f.id);console.log('  faces',faces);}
