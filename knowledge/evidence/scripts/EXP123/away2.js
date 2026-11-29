// joint counts of the away steps' step length and absolute increase, for one face fit
const R=process.argv[2],S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[3])).parsed),f=M.faces.find(x=>x.id===+process.argv[4]);
F.blendSurface(f.surface,f,M,{tolerance:1e-8});const A=globalThis.__away||[];
const sb=x=>x<1e-14?'<1e-14':x<1e-10?'<1e-10':x<1e-6?'<1e-6':'>=1e-6',ib=x=>x<1e-16?'<1e-16':x<1e-14?'<1e-14':x<1e-12?'<1e-12':x<1e-9?'<1e-9':'>=1e-9';
const t={};for(const a of A){const k=sb(a.step)+' m step, '+ib(a.inc)+' m increase';t[k]=(t[k]||0)+1;}
console.log('face',f.id,A.length,'away steps');for(const [k,v] of Object.entries(t).sort())console.log('  ',k,v);
const big=A.filter(a=>a.step>=1e-6&&a.inc<1e-12);if(big.length)console.log('  long step, rounding increase: distance',Math.min(...big.map(a=>a.d)).toExponential(2),'to',Math.max(...big.map(a=>a.d)).toExponential(2),'| iteration',Math.min(...big.map(a=>a.it)),'to',Math.max(...big.map(a=>a.it)));
const real=A.filter(a=>a.inc>=1e-12);if(real.length)console.log('  increase over 1e-12 m:',real.length,'| distance',Math.min(...real.map(a=>a.d)).toExponential(2),'to',Math.max(...real.map(a=>a.d)).toExponential(2),'| inc/step up to',Math.max(...real.map(a=>a.inc/a.step)).toExponential(2),'from',Math.min(...real.map(a=>a.inc/a.step)).toExponential(2));
