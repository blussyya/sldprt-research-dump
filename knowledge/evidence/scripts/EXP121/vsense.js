// EXP-121, after the blind disprove agent: does the support Parasolid's blend v counts from follow
// the blend's spine sense? From uv_poppy.jsonl (each edge's 2D v and its angle fraction from support
// 0 at both ends), each blend's start: support 0 if v matches the fraction, support 1 if it matches
// 1 - fraction (within 7e-3, as in EXP-121). Then the blend's spineSense from the file.
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),fs=require('fs');
const parts={f666f342:'/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt',
  '82981f2a':'/home/user/sldprt-research-dump/test files online/2013/82981f2a_head_back.sldprt'};
const blends={};for(const [k,f] of Object.entries(parts)){const M=N.build(S.readBrep(fs.readFileSync(f)).parsed);
  const seen=new Set();for(const fc of M.faces){const s=fc.surface;if(s.type==='blend'&&!seen.has(s)){seen.add(s);blends[k+':'+s.node]={spineSense:s.spineSense,sense:s.sense,senses:s.senses};}}}
const rows=fs.readFileSync('uv_poppy.jsonl','utf8').trim().split('\n').filter(l=>l.startsWith('{')).map(JSON.parse),by={};
for(const r of rows){const d0=Math.max(...r.v.map((v,i)=>Math.abs(v-r.f[i]))),d1=Math.max(...r.v.map((v,i)=>Math.abs(v-(1-r.f[i]))));
  const side=d0<7e-3&&d0<d1?0:d1<7e-3&&d1<d0?1:null;if(side===null)continue;(by[r.part+':'+r.blend]=by[r.part+':'+r.blend]||[]).push(side);}
const tab={};let mixed=0;
for(const [k,sides] of Object.entries(by)){if(new Set(sides).size>1){mixed++;continue;}const b=blends[k];if(!b)continue;const key=`spineSense ${b.spineSense}, v from support ${sides[0]}`;tab[key]=(tab[key]||0)+1;}
console.log(JSON.stringify(tab,null,1),'blends with mixed sides',mixed,'blends',Object.keys(by).length);
