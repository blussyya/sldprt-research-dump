// Quick facts: are 15506 and 15923 the same B-surface? Spine chart points and limits. Vertex positions.
const R=process.env.R||'/home/user/solidworks-converters';
const fs=require('fs');
const F='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const parsed=require(R+'/src').readBrep(fs.readFileSync(F)).parsed;
const N=require(R+'/src/brep/native').build(parsed);
const face=id=>N.faces.find(x=>x.id===id);
const b15483=face(13171).surface,crease=b15483.surfaces[1];
const s15506=b15483.surfaces[0].basis,s15923=crease.surfaces[0].basis;
let md=0;for(let i=0;i<s15506.ctrl.length;i++)for(let j=0;j<s15506.ctrl[0].length;j++)for(let k=0;k<3;k++)md=Math.max(md,Math.abs(s15506.ctrl[i][j][k]-s15923.ctrl[i][j][k]));
console.log('15506 vs 15923 max ctrl diff',md,'knots same',JSON.stringify(s15506.ku)===JSON.stringify(s15923.ku)&&JSON.stringify(s15506.kv)===JSON.stringify(s15923.kv));
for(const id of [2664,13194,13171]){const b=face(id).surface,sp=b.spine.type==='trimmed'?b.spine.basis:b.spine;
  console.log('face',id,'blend',b.node,'spine',sp.node,'start',JSON.stringify(sp.start),'end',JSON.stringify(sp.end));
  console.log(' chart',JSON.stringify(sp.chart));
  console.log(' blend start/end',JSON.stringify(b.start),JSON.stringify(b.end));}
console.log('crease spine chart',JSON.stringify(crease.spine.chart),JSON.stringify(crease.spine.start),JSON.stringify(crease.spine.end));
// the chart node: what else does it hold?
const m=new Map(parsed.nodes.map(n=>[n.index,n]));
for(const n of parsed.nodes)if(n.name==='INTERSECTION'&&[5689,17190,16794,16795,5704].includes(n.values.node_id)){const ch=m.get(n.values.chart);console.log('INTERSECTION',n.values.node_id,Object.keys(n.values),'chart keys',Object.keys(ch.values),JSON.stringify({...ch.values,hvec:undefined}));}
