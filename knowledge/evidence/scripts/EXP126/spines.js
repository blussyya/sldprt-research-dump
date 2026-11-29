// EXP-126: for each rolling-ball blend face, how its spine is defined: when the spine is an
// intersection of two surfaces, whether each is an offset of one of the blend's supports by the
// radius (the same node or the same geometry), and the support's type. CONV picks the converter.
// usage: node spines.js <parts...>
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),Nt=require(R+'/src/brep/native'),fs=require('fs'),path=require('path');
const tally={};const key=k=>tally[k]=(tally[k]||0)+1;
const same=(a,b)=>a===b||(a&&b&&a.type===b.type&&JSON.stringify(a.ctrl||a.p||null)===JSON.stringify(b.ctrl||b.p||null)&&JSON.stringify(a.ku||null)===JSON.stringify(b.ku||null));
for(const file of process.argv.slice(2)){let M;try{M=Nt.build(S.readBrep(fs.readFileSync(file)).parsed);}catch(e){continue;}
  const seen=new Set();
  for(const f of M.faces){const b=f.surface;if(b.type!=='blend'||seen.has(b))continue;seen.add(b);
    const r=Math.abs(b.range[0]);if(Math.abs(Math.abs(b.range[1])-r)>1e-12||r<1e-12){key('not constant-radius');continue;}
    let c=b.spine;if(c.type==='trimmed')c=c.basis;if(c.type!=='intersection'){key('spine '+c.type);continue;}
    const m=b.surfaces.map((Sup,i)=>{const k=c.surfaces.findIndex(O=>O.type==='offset'&&same(O.basis,Sup)&&Math.abs(Math.abs(O.d)-r)<1e-12);return k<0?'none':'offset';});
    const desc=b.surfaces.map((Sup,i)=>Sup.type+':'+m[i]).join(' + ');key('intersection; '+desc);
    if(path.basename(file).startsWith('f666f342')&&f.id===2664)console.log('face 2664 supports',b.surfaces.map(s=>s.type),'spine surfaces',c.surfaces.map(s=>s.type+(s.type==='offset'?' d '+s.d+' basis '+s.basis.type:'')));}}
for(const [k,v] of Object.entries(tally).sort((a,b)=>b[1]-a[1]))console.log(String(v).padStart(5),k);
