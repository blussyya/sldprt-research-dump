// Reads sweep.out.jsonl and counts, per claim 2 and claim 3.
const fs=require('fs');
const L=fs.readFileSync(__dirname+'/sweep.out.jsonl','utf8').trim().split('\n').map(JSON.parse);
const BAR=1e-8;
const loadFail=L.filter(r=>r.loadError),edges=L.filter(r=>!r.loadError),skipped=edges.filter(r=>r.skipped),errs=edges.filter(r=>r.error),ok=edges.filter(r=>r.ends&&r.ends.length===2&&!r.error);
console.log('load failures',loadFail.length,loadFail.map(r=>r.file).join(' | '));
console.log('edges',edges.length,'skipped (blend)',skipped.length,'errors',errs.length,'evaluated',ok.length,'files with such edges',new Set(ok.map(r=>r.file)).size);
if(errs.length)console.log('errors:',errs.slice(0,5).map(r=>r.file+' '+r.edge+' '+r.error));
console.log('trim-to-vertex match by stored points agrees with sense rule:',ok.filter(r=>r.matchAgree).length,'of',ok.length);
const surf={};for(const r of ok)surf[r.surface]=(surf[r.surface]||0)+1;console.log('surfaces',JSON.stringify(surf));
const ends=ok.flatMap(r=>r.ends.map((x,i)=>({...x,file:r.file,edge:r.edge,end:i,etol:r.etol,surface:r.surface})));
const tolOf=x=>Math.max(x.vtol||0,x.etol||0);
const f=x=>x.toExponential(3);
// claim 2a: projection misses by more than the bar, trim end doesn't
const A=ends.filter(x=>x.dMain>BAR&&x.dTrim<=BAR);
console.log(`\n[2a] ends with main projection > ${BAR} and trim end <= ${BAR}: ${A.length}`);A.forEach(x=>console.log('  ',x.file.slice(0,40),'edge',x.edge,'end',x.end,'dMain',f(x.dMain),'dTrim',f(x.dTrim),'arc main->trim',f(x.arcMain)));
const A2=ends.filter(x=>x.dMain>BAR&&x.dTrim<x.dMain);
console.log(`[2a'] ends with main projection > ${BAR} and trim end nearer than the projection (any distance): ${A2.length}`);A2.forEach(x=>console.log('  ',x.file.slice(0,40),'edge',x.edge,'end',x.end,'dMain',f(x.dMain),'dTrim',f(x.dTrim),'tol',f(tolOf(x)),'arc',f(x.arcMain)));
const both=ends.filter(x=>x.dMain>BAR&&x.dTrim>BAR);
console.log(`[2a''] ends where both miss by more than ${BAR}: ${both.length} (edges ${new Set(both.map(x=>x.file+'#'+x.edge)).size}); over the vertex tolerance (projection): ${both.filter(x=>x.dMain>tolOf(x)).length}`);
both.sort((a,b)=>b.dMain-a.dMain).slice(0,8).forEach(x=>console.log('  ',x.file.slice(0,40),'edge',x.edge,'end',x.end,x.surface,'dMain',f(x.dMain),'dTrim',f(x.dTrim),'tol',f(tolOf(x))));
// claim 2b: trim ends further from the vertex than the projection
const gap=x=>x.dTrim-x.dMain;
const B=ends.filter(x=>x.dTrim>x.dMain);
const Bedges=new Set(B.map(x=>x.file+'#'+x.edge));
console.log(`\n[2b] ends with trim end further than main's projection: ${B.length} ends on ${Bedges.size} edges`);
for(const th of [1e-12,1e-10,1e-9,1e-8,1e-7,1e-6]){const s=B.filter(x=>gap(x)>th);console.log(`   by more than ${th}: ${s.length} ends on ${new Set(s.map(x=>x.file+'#'+x.edge)).size} edges`);}
const Bbar=ends.filter(x=>x.dTrim>BAR&&x.dMain<=BAR);
console.log(`   trim end over ${BAR} while projection within it: ${Bbar.length} ends on ${new Set(Bbar.map(x=>x.file+'#'+x.edge)).size} edges; of these trim over the vertex tolerance: ${Bbar.filter(x=>x.dTrim>tolOf(x)).length}`);
console.log('   largest dTrim-dMain:');B.sort((a,b)=>gap(b)-gap(a)).slice(0,6).forEach(x=>console.log('    ',x.file.slice(0,40),'edge',x.edge,'end',x.end,'dMain',f(x.dMain),'dTrim',f(x.dTrim),'tol',f(tolOf(x))));
// claim 3: seeded copy
const S3=ends.filter(x=>x.dSeed!==undefined);
console.log(`\n[3] ends with a seeded result: ${S3.length}; seeded passed a seed: ${S3.filter(x=>x.seedArg!==undefined&&x.seedArg!==null).length}`);
const worse=S3.filter(x=>x.dSeed>x.dMain),moved=S3.filter(x=>x.tSeed!==x.tMain),nearer=S3.filter(x=>x.dSeed<x.dMain);
console.log(`   seeded distance > main distance: ${worse.length}; parameter changed: ${moved.length}; distance reduced: ${nearer.length}`);
nearer.forEach(x=>console.log('    moved nearer:',x.file.slice(0,40),'edge',x.edge,'end',x.end,'dMain',f(x.dMain),'dSeed',f(x.dSeed),'arc seed->trim',f(x.arcSeed),'chord',f(x.chordSeed),'arc main->trim',f(x.arcMain)));
moved.filter(x=>!(x.dSeed<x.dMain)).slice(0,10).forEach(x=>console.log('    moved, not nearer:',x.file.slice(0,40),'edge',x.edge,'end',x.end,'tMain',x.tMain,'tSeed',x.tSeed,'dMain',f(x.dMain),'dSeed',f(x.dSeed)));
// is the kept (seeded) foot at the trim end's place? arc between foot and trim end vs what the two distances allow
const away=x=>x.arcSeed>2*(x.dSeed+x.dTrim)+1e-9&&x.arcSeed>1.5*x.chordSeed+1e-12;
const W=S3.filter(away);
console.log(`   seeded foot away from its trim end (arc > 2(dSeed+dTrim)+1e-9 and arc > 1.5 chord): ${W.length}`);
W.slice(0,20).forEach(x=>console.log('    ',x.file.slice(0,40),'edge',x.edge,'end',x.end,x.surface,'tSeed',x.tSeed,'tTrim',x.tTrim,'dSeed',f(x.dSeed),'dTrim',f(x.dTrim),'tol',f(tolOf(x)),'arc',f(x.arcSeed),'chord',f(x.chordSeed)));
const Wm=ends.filter(x=>x.arcMain>2*(x.dMain+x.dTrim)+1e-9&&x.arcMain>1.5*x.chordMain+1e-12);
console.log(`   main foot away from its trim end (same test): ${Wm.length}`);
Wm.slice(0,20).forEach(x=>console.log('    ',x.file.slice(0,40),'edge',x.edge,'end',x.end,x.surface,'tMain',x.tMain,'tTrim',x.tTrim,'dMain',f(x.dMain),'dTrim',f(x.dTrim),'arc',f(x.arcMain),'chord',f(x.chordMain)));
// the arc test's spread on the ordinary ends (where it should be about the chord)
const ratios=S3.filter(x=>x.chordSeed>1e-12).map(x=>x.arcSeed/x.chordSeed).sort((a,b)=>a-b);
console.log('   arc/chord seeded (where chord>1e-12): n',ratios.length,'median',ratios[ratios.length>>1],'max',ratios[ratios.length-1]);
// ends the seed moved by a real amount
const real=S3.filter(x=>x.dMain-x.dSeed>1e-12);
console.log(`\n[3'] ends the seed moved nearer by more than 1e-12 m: ${real.length}`);real.forEach(x=>console.log('   ',x.file.slice(0,40),'edge',x.edge,'end',x.end,'dMain',f(x.dMain),'dSeed',f(x.dSeed)));
console.log(`   seeded ends still over the vertex/edge tolerance: ${S3.filter(x=>x.dSeed>tolOf(x)).length}`,S3.filter(x=>x.dSeed>tolOf(x)).map(x=>x.file.slice(0,12)+' '+x.edge+' end '+x.end+' '+f(x.dSeed)).join('; '));
