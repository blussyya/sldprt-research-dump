// Summary of b1_scan.jsonl for claims 2 and 3. node b2_summary.js [jsonl]
const fs=require('fs'),path=require('path');
const L=fs.readFileSync(path.join(__dirname,process.argv[2]||'b1_scan.jsonl'),'utf8').trim().split('\n').map(x=>JSON.parse(x));
const BAR=1e-8,fmt=x=>x===undefined?'-':Number(x).toExponential(2);
const loadErr=L.filter(r=>r.loadError),recs=L.filter(r=>!r.loadError);
const parts=new Set(recs.map(r=>r.file));
console.log('load failures',loadErr.length,loadErr.map(r=>r.file.slice(0,12)).join(' '));
const by=role=>recs.filter(r=>role==='edge'?r.role==='edge':r.role!=='edge');
for(const role of ['edge','fin']){
  const R=by(role),skip=R.filter(r=>r.skip),err=R.filter(r=>r.err),ok=R.filter(r=>r.ends);
  console.log(`\n== ${role} curves that are trimmed SP_CURVEs, two different vertices: ${R.length} (parts ${new Set(R.map(r=>r.file)).size}); not evaluable ${skip.length} [${[...new Set(skip.map(r=>r.skip))].join('|')}], errors ${err.length}, measured ${ok.length}`);
  if(role==='edge')console.log('   of which tolerant (e.curve is a fin curve)',ok.filter(r=>r.tolerant).length);
  const ends=ok.flatMap(r=>r.ends.map((x,j)=>({r,j,...x})));
  // control: the dense profile's global minimum should be ~0 for almost every end
  const tm=ends.map(x=>x.mins[0][1]).sort((a,b)=>a-b);
  console.log('   control: dense-profile minimum distance: median',fmt(tm[tm.length>>1]),'ends over 1e-8:',tm.filter(x=>x>BAR).length,'of',tm.length);
  const A=ends.filter(x=>x.proj.d>BAR&&x.trim.d<=BAR);
  console.log('   ends with projection > 1e-8 and trim end <= 1e-8:',A.length,'on edges',[...new Set(A.map(x=>x.r.file.slice(0,8)+':'+x.r.edge))].join(' '));
  for(const x of A)console.log('     ',x.r.file.slice(0,8),'edge',x.r.edge,x.r.role,'end',x.j,'surf',x.r.surf,x.r.basisSurf||'','proj',fmt(x.proj.d),'trim',fmt(x.trim.d),'dense min',fmt(x.mins[0][1]),'seed',fmt(x.seed.d));
  const A2=ends.filter(x=>x.proj.d>BAR&&x.trim.d>BAR&&x.trim.d<x.proj.d/10);
  console.log('   ends with projection > 1e-8 and trim end > 1e-8 but 10x nearer:',A2.length);
  for(const x of A2.slice(0,15))console.log('     ',x.r.file.slice(0,8),'edge',x.r.edge,x.r.role,'end',x.j,'surf',x.r.surf,'proj',fmt(x.proj.d),'trim',fmt(x.trim.d),'dense min',fmt(x.mins[0][1]),'seed',fmt(x.seed.d),'vtol',fmt(x.r.vtol[x.j]),'etol',fmt(x.r.edgeTol));
  // foot-finder failures: projection worse than the dense profile's best by more than 1e-9
  const FF=ends.filter(x=>x.proj.d>x.mins[0][1]+1e-9);
  console.log('   ends where curveProject is >1e-9 worse than the dense profile:',FF.length);
  for(const x of FF.slice(0,20))console.log('     ',x.r.file.slice(0,8),'edge',x.r.edge,x.r.role,'end',x.j,'surf',x.r.surf,x.r.basisSurf||'','n',x.r.nctrl,'proj',fmt(x.proj.d),'t',x.proj.t.toFixed(6),'dense',fmt(x.mins[0][1]),'t',x.mins[0][0].toFixed(6),'trim',fmt(x.trim.d),'t',x.trim.t,'seed',fmt(x.seed.d),'t',x.seed.t.toFixed(6));
  const P=ends.filter(x=>x.proj.d>BAR);
  console.log('   ends with projection > 1e-8 (any trim):',P.length,'on',new Set(P.map(x=>x.r.file+x.r.edge+x.r.role)).size,'curves');
  // trim further than the projection
  const T=ends.filter(x=>x.trim.d>x.proj.d*(1+1e-6)+1e-15);
  const Tbar=T.filter(x=>x.trim.d>BAR),Tcurves=new Set(T.map(x=>x.r.file+x.r.edge+x.r.role)),TbarC=new Set(Tbar.map(x=>x.r.file+x.r.edge+x.r.role));
  const tolOf=x=>Math.max(x.r.edgeTol||0,x.r.vtol[x.j]||0);
  console.log('   ends where the trim end is further than the projection:',T.length,'on',Tcurves.size,'curves; trim > 1e-8 there:',Tbar.length,'ends on',TbarC.size,'curves; trim beyond max(edge, vertex) tolerance:',T.filter(x=>x.trim.d>tolOf(x)).length);
  const g=Tbar.map(x=>x.trim.d).sort((a,b)=>a-b);if(g.length)console.log('     trim distance there (over 1e-8): min',fmt(g[0]),'median',fmt(g[g.length>>1]),'max',fmt(g[g.length-1]));
  for(const x of T.filter(x=>x.trim.d>tolOf(x)).slice(0,10))console.log('     beyond tol:',x.r.file.slice(0,8),'edge',x.r.edge,x.r.role,'end',x.j,'trim',fmt(x.trim.d),'proj',fmt(x.proj.d),'tol',fmt(tolOf(x)));
  // claim 3: where the seeded projection gives a different foot from main's
  const C=ends.filter(x=>Math.abs(x.seed.t-x.proj.t)>1e-9);
  console.log('   ends where the seed changes the foot (|dt| > 1e-9):',C.length,'on',new Set(C.map(x=>x.r.file+x.r.edge+x.r.role)).size,'curves');
  for(const x of C.slice(0,40))console.log('     ',x.r.file.slice(0,8),'edge',x.r.edge,x.r.role,'end',x.j,'surf',x.r.surf,'proj t',x.proj.t.toFixed(9),fmt(x.proj.d),'-> seed t',x.seed.t.toFixed(9),fmt(x.seed.d),'trim t',x.trim.t,fmt(x.trim.d),'|seed-trim| dt',fmt(Math.abs(x.seed.t-x.trim.t)));
  // ends with two or more feet within 1e-7 m at different parameters: the nearer is decided by noise
  const AMB=ends.filter(x=>{const m=x.mins.filter(q=>q[1]<1e-7);return m.some(q=>Math.abs(q[0]-m[0][0])>1e-6);});
  console.log('   ends with two feet within 1e-7 m at parameters > 1e-6 apart:',AMB.length);
  for(const x of AMB.slice(0,20))console.log('     ',x.r.file.slice(0,8),'edge',x.r.edge,x.r.role,'end',x.j,'surf',x.r.surf,'n',x.r.nctrl,'range',x.r.range.map(v=>v.toFixed(4)).join('..'),'feet',x.mins.filter(q=>q[1]<1e-7).map(q=>q[0].toFixed(6)+'@'+fmt(q[1])).join(' '),'| proj',x.proj.t.toFixed(6),'seed',x.seed.t.toFixed(6),'trim',x.trim.t);
}
console.log('\nparts measured',parts.size);
