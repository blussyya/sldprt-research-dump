// Controls 1: (a) own evaluator vs the converter's on the support surfaces; (b) Parasolid's chart
// points against the supports with the own foot finder: signed offsets (normal convention) and
// residuals. Parsing only from the converter (native.build), geometry from lib.js.
const R='/home/user/solidworks-converters';
const fs=require('fs'),L=require('./lib');
const F='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const N=require(R+'/src/brep/native').build(require(R+'/src').readBrep(fs.readFileSync(F)).parsed);
const G=require(R+'/src/geom/eval');
const face=id=>N.faces.find(f=>f.id===id);
const e=x=>x.toExponential(2);
// (a) evaluator agreement
const surfs=new Map();
const collect=s=>{if(!s||surfs.has(s.node+':'+s.type))return;surfs.set(s.node+':'+s.type,s);
  if(s.type==='offset')collect(s.basis);if(s.type==='blend'){s.surfaces.forEach(collect);const sp=s.spine.type==='trimmed'?s.spine.basis:s.spine;if(sp.surfaces)sp.surfaces.forEach(collect);}};
for(const id of [2664,13194,13093])collect(face(id).surface);
for(const s of surfs.values())if(s.type==='bspline'){const [[u0,u1],[v0,v1]]=L.prange(s);let m=0,md=0;
  for(let k=0;k<400;k++){const u=u0+(u1-u0)*Math.random(),v=v0+(v1-v0)*Math.random(),a=L.surf(s,u,v),b=G.surfaceEval(s,u,v);
    m=Math.max(m,L.dist(a.p,b.p));md=Math.max(md,L.dist(a.su,b.du)/L.norm(b.du),L.dist(a.sv,b.dv)/L.norm(b.dv));}
  console.log('evaluator: bspline',s.node,'max point diff',e(m),'m; max rel derivative diff',e(md));}
// identical bases?
const byNode=n=>[...surfs.values()].find(s=>s.node===n&&s.type==='bspline');
const same=(a,b)=>JSON.stringify([a.ctrl,a.weights,a.ku,a.kv])===JSON.stringify([b.ctrl,b.weights,b.ku,b.kv]);
console.log('15506 and 15923 identical data:',same(byNode(15506),byNode(15923)));
// (b) charts
const report=(name,pts,s,expect)=>{let out=[];for(const q of pts){const f=L.foot(s,q);out.push(f);}
  console.log(name,'on bspline',s.node,'signed d (natural normal):',out.map(f=>(f.d*1e3).toFixed(9)).join(' '),'mm; |d-('+expect+')| max',e(Math.max(...out.map(f=>Math.abs(f.d-expect)))),'side max',e(Math.max(...out.map(f=>f.side))),'param out-of-range',e(s._out||0));return out;};
for(const id of [2664,13194]){const b=face(id).surface,sp=b.spine;
  console.log('FACE',id,'supports',b.surfaces.map(s=>s.node).join(','),'spine offsets',sp.surfaces.map(s=>s.node+'('+s.basis.node+' d '+s.d+')').join(','));
  for(const s of b.surfaces){report(' spine chart',sp.chart,s,NaN);}
  for(const lim of [sp.start,sp.end].filter(Boolean)){const f=b.surfaces.map(s=>L.foot(s,lim.p));
    console.log(' spine limit',lim.type,'signed d',f.map(x=>(x.d*1e3).toFixed(12)).join(', '),'mm; normals dot',L.dot(f[0].n,f[1].n).toFixed(15));}
  for(const l of face(id).loops)for(const co of l.coedges){const ed=N.edges.get(co.edge),c=ed.curve.basis;const bb=c.surfaces.find(s=>s.type==='blendBound'),S=c.surfaces.find(s=>s.type==='bspline');
    report(' edge '+ed.id+' chart ('+c.chart.length+' pts, boundary '+bb.boundary+')',c.chart,S,0);}
}
{const b=face(13093).surface,sp=b.spine,B=byNode(15506),A=byNode(15923),D=byNode(15500);
  console.log('FACE 13093 support0 offset',b.surfaces[0].d,'of',b.surfaces[0].basis.node,'; support1 crease blend',b.surfaces[1].node,'range',b.surfaces[1].range);
  report(' spine 16794 chart',sp.chart,B,NaN);
  const K=b.surfaces[1].spine;report(' crease 16795 chart',K.chart,A,NaN);report(' crease 16795 chart',K.chart,D,0);
}
