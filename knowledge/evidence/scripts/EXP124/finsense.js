// EXP-124: fins whose curve is a TRIMMED_CURVE on a '-' basis. The reader's pcurves[].sameSense leaves
// out the basis's sense (the edge's own curve includes it), and a tolerant edge takes its first fin's
// curve and sense. Counts, over the parts given: fins with a trimmed curve, those on a '-' basis, by
// basis type; and tolerant edges whose own sense comes from such a fin, by curve type.
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),fs=require('fs'),path=require('path');
const cnt={fins:0,trimmed:0,minus:{},tolerantFromMinus:{}},list=[];
for(const file of process.argv.slice(2)){let M;try{M=N.build(S.readBrep(fs.readFileSync(file)).parsed);}catch(err){continue;}
  for(const e of M.edges.values())(e.pcurves||[]).forEach((pc,i)=>{cnt.fins++;const k=pc.curve;if(k.type!=='trimmed')return;cnt.trimmed++;
    if((k.basisSense||1)>0)return;const t=k.basis.type;cnt.minus[t]=(cnt.minus[t]||0)+1;
    if(e.tolerant&&i===0){cnt.tolerantFromMinus[t]=(cnt.tolerantFromMinus[t]||0)+1;if(t!=='spcurve')list.push({part:path.basename(file).slice(0,40),edge:e.id,basis:t,sameSense:e.sameSense});}});}
console.log(JSON.stringify(cnt));for(const q of list.slice(0,40))console.log(JSON.stringify(q));console.log('non-SP_CURVE tolerant edges from a - basis fin:',list.length);
