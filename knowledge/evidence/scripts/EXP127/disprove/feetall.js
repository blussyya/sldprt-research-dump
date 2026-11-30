// Every foot (stationary point of the distance) of the spine's chart and limit points on each
// support, from a multi-start grid over the extended parameter range: shows whether a chart point
// is r from a support through some foot even when the nearest foot is closer.
// usage: node feetall.js <converter root> <part> <faceId>
const fs=require('fs');const [R,part,fid]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const {dist,sub,dot,norm}=require('./nurbs');const {sheet,foot}=require('./exact');
const f=N.faces.find(x=>x.id===+fid),b=f.surface,r=Math.abs(b.range[0]);let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
const sheets=b.surfaces.map(S=>{try{return sheet(S);}catch(e){return null;}});
const pts=[...sp.chart.map((q,k)=>['chart'+k,q]),...[sp.start,sp.end].filter(Boolean).flatMap(L=>L.hvec.map((q,k)=>[L.type+k,q]))];
for(const [name,q] of pts){const line=[name,q.map(x=>x.toFixed(7)).join(',')];
  sheets.forEach((sh,i)=>{if(!sh){line.push('s'+i+':crease');return;}const S=sh.S,nu=S.ctrl.length-1,nv=S.ctrl[0].length-1,U0=S.ku[S.du],U1=S.ku[nu+1],V0=S.kv[S.dv],V1=S.kv[nv+1];
    const found=[];for(let a=-6;a<=16;a++)for(let c=-6;c<=16;c++){const u=U0+(U1-U0)*a/10,v=V0+(V1-V0)*c/10;
      let ft;try{ft=foot(sh,q,[u,v]);}catch(e){continue;}if(!isFinite(ft.d))continue;
      const w=sub(q,ft.p);const lat=norm(sub(w,ft.n.map(x=>x*ft.d)));if(lat>1e-10)continue;
      if(!found.some(g=>dist(g.p,ft.p)<1e-9))found.push(ft);}
    found.sort((x,y)=>Math.abs(x.d-r)-Math.abs(y.d-r));
    line.push('s'+i+':'+found.slice(0,3).map(ft=>`d-r=${(ft.d-r).toExponential(2)}@(${ft.u.toFixed(4)},${ft.v.toFixed(4)})${ft.out?'X':''}`).join(' ')+` [${found.length} feet]`);});
  console.log(line.join(' | '));}
