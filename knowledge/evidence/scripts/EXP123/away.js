// count the away steps in one face fit: how many, and how big the increase that set them off was
const R=process.argv[2],S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[3])).parsed),f=M.faces.find(x=>x.id===+process.argv[4]),t0=Date.now();
const r=F.blendSurface(f.surface,f,M,{tolerance:1e-8}),A=globalThis.__away||[];
console.log('face',f.id,((Date.now()-t0)/1000).toFixed(1),'s error',r.error.toExponential(3),'| project1 calls',globalThis.__p1||0,'| away steps',A.length);
const b=[0,0,0,0,0];for(const a of A){const q=a.inc/Math.max(a.d,1e-300);b[q<1e-15?0:q<1e-12?1:q<1e-9?2:q<1e-3?3:4]++;}
console.log('  increase / distance: under 1e-15',b[0],'| 1e-15..1e-12',b[1],'| 1e-12..1e-9',b[2],'| 1e-9..1e-3',b[3],'| over 1e-3',b[4]);
const st=[0,0,0,0];for(const a of A)st[a.step<1e-14?0:a.step<1e-10?1:a.step<1e-6?2:3]++;
console.log('  step length: under 1e-14 m',st[0],'| 1e-14..1e-10',st[1],'| 1e-10..1e-6',st[2],'| over 1e-6',st[3],'| by function',JSON.stringify(A.reduce((o,a)=>(o[a.w]=(o[a.w]||0)+1,o),{})));
