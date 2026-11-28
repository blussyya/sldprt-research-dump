// Part A only: procedural.resolve with main and with the seeded copy; edge 152's reported fit and
// every edge whose fit changed between the two. node a6_resolveA.js [main|seed]
const which=process.argv[2]||'main',R=which==='main'?'/home/user/solidworks-converters':'/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),P=require(R+'/src/brep/procedural'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2025/f0b9a118_Standoff_M3x0.5_37 mm_Male to Female.SLDPRT';
const t=Date.now(),X=P.resolve(N.build(S.readBrep(fs.readFileSync(file)).parsed));
const fits={};for(const e of X.edges.values())if(e.fit!==undefined)fits[e.id]=e.fit;
fs.writeFileSync(__dirname+'/a6_resolveA.'+which+'.json',JSON.stringify(fits));
console.log(which,'resolve',((Date.now()-t)/1000).toFixed(1)+'s','report.errors.curve',X.report.errors.curve,'edge 152 fit',X.edges.get(152).fit,'fitted edges',Object.keys(fits).length,'over 1e-8',Object.entries(fits).filter(([k,v])=>v>1e-8).map(([k,v])=>k+':'+v.toExponential(2)).join(' '));
