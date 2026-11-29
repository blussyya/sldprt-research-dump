// away steps in one face fit, by function, surface size, increase and iteration
const R=process.argv[2],S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[3])).parsed),f=M.faces.find(x=>x.id===+process.argv[4]),t0=Date.now();
const r=F.blendSurface(f.surface,f,M,{tolerance:1e-8}),A=globalThis.__away||[];
console.log('face',f.id,((Date.now()-t0)/1000).toFixed(1),'s error',r.error.toExponential(3),'| bsplineProject1 calls',globalThis.__p1||0,'bsplineNewton calls',globalThis.__nw||0,'| away steps',A.length);
const t={};for(const a of A){const k=a.w+' '+a.n+' inc '+(a.inc<1e-12?'<1e-12':a.inc<1e-9?'<1e-9':a.inc<1e-6?'<1e-6':'>=1e-6')+' step '+(a.step<1e-10?'<1e-10':a.step<1e-6?'<1e-6':'>=1e-6');t[k]=(t[k]||0)+1;}
for(const [k,v] of Object.entries(t).sort((a,b)=>b[1]-a[1]))console.log('  ',k,v);
const its={};for(const a of A)its[a.it]=(its[a.it]||0)+1;console.log('  by iteration',JSON.stringify(its));
const L=globalThis.__bp;if(L){console.log('bsplineProject on the 3x96 surface:',L.n,'calls; foot distance',JSON.stringify(L.d));for(const [k,v] of [...L.st].sort((a,b)=>b[1]-a[1]).slice(0,6))console.log('  ',v,k);}
