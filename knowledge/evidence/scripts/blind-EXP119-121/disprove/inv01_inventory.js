// inventory of blends, faces per blend surface, SP_CURVE edges on blends and their fins
const {load,FACE}=require('./lib');
const file=process.argv[2]||FACE;
const t0=Date.now();const {M,G}=load(file);console.log('load ms',Date.now()-t0,'faces',M.faces.length,'edges',M.edges.size);
const facesOn=new Map();for(const f of M.faces){if(!facesOn.has(f.surface))facesOn.set(f.surface,[]);facesOn.get(f.surface).push(f);}
const blends=[...facesOn.keys()].filter(s=>s.type==='blend');
console.log('blend surfaces',blends.length);
const sd=s=>s?s.type+(s.node||'')+(s.type==='offset'?'('+sd(s.basis)+' d='+s.d+')':'')+(s.type==='bspline'?'['+s.ctrl.length+'x'+s.ctrl[0].length+']':''):'null';
for(const b of blends){const fs=facesOn.get(b);
  let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
  console.log('blend',b.node,'type',b.blendType,'range',b.range,'faces',fs.map(f=>f.id).join(','),'supports',b.surfaces.map(sd).join(' & '),'senses',b.senses,'spine',sp.type+(sp.node||''),sp.type==='intersection'?sp.surfaces.map(sd).join(' x '):'', 'start',b.start&&b.start.type,'end',b.end&&b.end.type);}
// faces on surface types
const cnt={};for(const f of M.faces){cnt[f.surface.type]=(cnt[f.surface.type]||0)+1;}console.log('faces by surface type',cnt);
// SP_CURVE edges on blend
let n=0;const rows=[];
for(const e of M.edges.values()){let c=e.curve;if(c.type==='trimmed')c=c.basis;if(c.type!=='spcurve')continue;
  if(c.surface.type!=='blend')continue;n++;
  const [a,z]=G.curveRange(c.c2);let us=[],vs=[];for(let i=0;i<=24;i++){const q=G.curvePoint(c.c2,a+(z-a)*i/24);us.push(q[0]);vs.push(q[1]);}
  const fins=(e.pcurves||[]).map(pc=>{let k=pc.curve;if(k.type==='trimmed')k=k.basis;return pc.face+':'+k.type+(k.type==='spcurve'?'/'+sd(k.surface):'');});
  rows.push([e.id,'blend'+c.surface.node,'u',Math.min(...us).toFixed(4),Math.max(...us).toFixed(4),'v',Math.min(...vs).toFixed(4),Math.max(...vs).toFixed(4),'tol',e.tolerance,'tolerant',e.tolerant,'fins',fins.join(' ')].join(' '));}
console.log('SP_CURVE edges on blends',n);for(const r of rows)console.log(r);
