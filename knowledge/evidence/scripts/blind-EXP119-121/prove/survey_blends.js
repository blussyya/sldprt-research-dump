// Survey: multi-face blends, their supports and spines; B-surface 15500; ids of edges 1171, 11067, 11272.
const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const desc=s=>s?(s.type+(s.node||'')+(s.type==='offset'?'('+desc(s.basis)+' d='+s.d+')':'')+(s.type==='bspline'?'['+s.ctrl.length+'x'+s.ctrl[0].length+' ku '+s.ku[s.du]+'..'+s.ku[s.ctrl.length]+' kv '+s.kv[s.dv]+'..'+s.kv[s.ctrl[0].length]+']':'')):'null';
const facesOn=new Map();for(const f of M.faces){if(!facesOn.has(f.surface))facesOn.set(f.surface,[]);facesOn.get(f.surface).push(f);}
for(const [s,fl] of facesOn){if(s.type!=='blend'||fl.length<2)continue;
  let sp=s.spine;if(sp.type==='trimmed')sp=sp.basis;
  console.log('blend',s.node,'r',s.range,'faces',fl.map(f=>f.id+'/'+f.displayId),'supports',s.surfaces.map(desc),'spine',sp.type,sp.type==='intersection'?sp.surfaces.map(desc)+' chart '+sp.chart.length:'', 'start',s.start&&s.start.type,'end',s.end&&s.end.type);}
// find node 15500 anywhere
const seen=new Set();
function walk(o,d){if(!o||typeof o!=='object'||seen.has(o)||d>6)return;seen.add(o);if(o.node===15500&&o.type){console.log('node 15500:',desc(o));}for(const k of Object.keys(o))walk(o[k],d+1);}
for(const f of M.faces)walk(f.surface,0);
for(const id of [1171,11067,11272,1192,1232,1206,11862]){const e=M.edges.get(id);
  const byDisp=[...M.edges.values()].find(x=>x.displayId===id);
  console.log('edge',id,e?('found by id; displayId '+e.displayId+' curve '+e.curve.type+' pcurves '+(e.pcurves||[]).length):'not by id',byDisp?('found by displayId: id '+byDisp.id):'');}
