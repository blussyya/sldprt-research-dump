// Scan blend faces: fit each with the converter (78cfd94), then measure both boundary rows against
// the exact contact curves with the own solver (exact.js), no march needed: at each row point X the
// ball configuration whose contact P_i lies on the plane through X normal to the row's tangent,
// seeded from own feet of X and of X + a_i n_i, carried along the row. Distance |X - P_i|.
// Faces with a support the own solver can't take (a blend of nonzero radius, swept, spun, a crease)
// are listed as not checked.
// usage: node scan.js <converter root> <part> <out.jsonl> [faceId...]   (all blend faces if none)
'use strict';
const fs=require('fs');const [R,part,outp,...only]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const Nm=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const Fit=require(R+'/src/brep/fit');
const {surf,dist,sub,add,mul,dot,cross,norm,unit}=require('./nurbs');const {blendSolver,sheet,foot}=require('./exact');
const done=new Set();if(fs.existsSync(outp))for(const l of fs.readFileSync(outp,'utf8').split('\n'))if(l.trim())done.add(JSON.parse(l).face);
const faces=Nm.faces.filter(f=>f.surface.type==='blend'&&(!only.length||only.includes(String(f.id))));
for(const f of faces){if(done.has(f.id))continue;const b=f.surface,r=Math.abs(b.range[0]);const rec={face:f.id,blend:b.node,types:b.surfaces.map(s=>s.type+(s.type==='offset'?'('+s.basis.type+')':''))};
  const t=Date.now();
  try{
    if(b.blendType!=='R'&&b.blendType!=='E')throw Error('type '+b.blendType);
    if(Math.abs(Math.abs(b.range[1])-r)>1e-12)throw Error('variable radius');
    let sheets;try{sheets=b.surfaces.map(sheet);}catch(e){rec.skip='support: '+e.message;}
    const fr=Fit.blendSurface(b,f,Nm,{tolerance:1e-8});rec.reported=fr.error;rec.secs=(Date.now()-t)/1000;
    if(!rec.skip){
      // offset signs from the spine chart (median over chart points of the signed foot distance)
      let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
      const chart=sp.type==='intersection'?sp.chart:[];const a=[0,0],chk=[0,0];
      for(const i of [0,1]){const ds=chart.map(q=>foot(sheets[i],q).d).filter(isFinite);if(!ds.length)throw Error('no chart');
        ds.sort((x,y)=>Math.abs(Math.abs(x)-r)-Math.abs(Math.abs(y)-r));a[i]=Math.sign(ds[0])*r;chk[i]=Math.abs(Math.abs(ds[0])-r);}
      rec.chartCheck=Math.max(...chk);
      if(rec.chartCheck>1e-9)rec.note='chart not at r from a support ('+rec.chartCheck.toExponential(1)+')';
      const Sv=blendSolver(b.surfaces,r,a),S=fr.surface;
      const us=[];for(let k=0;k<=400;k++)us.push(k/400);for(let e=-8;e<=-3;e+=0.5){us.push(Math.pow(10,e));us.push(1-Math.pow(10,e));}us.sort((x,y)=>x-y);
      rec.rows=[0,1].map(i=>{let x=null,max=0,at=null,fails=0;const j=1-i;
        for(const u of us){const e=surf(S,u,i),X=e.p,tr=unit(e.du);
          if(!x){const fi=foot(sheets[i],X),c=add(fi.p,mul(fi.n,a[i])),fj=foot(sheets[j],c);x=i===0?[fi.u,fi.v,fj.u,fj.v]:[fj.u,fj.v,fi.u,fi.v];}
          const B=Sv.ballSt((c,P0,P1)=>dot(sub(i?P1:P0,X),tr),x);
          if(!(B.res<1e-13)){fails++;x=null;continue;}x=B.x;
          const d=dist(X,B.P[i]);if(d>max){max=d;at=u;}}
        return {max,at,fails};});
      rec.maxRow=Math.max(rec.rows[0].max,rec.rows[1].max);
    }
  }catch(e){rec.err=e.message;}
  rec.totalSecs=(Date.now()-t)/1000;
  fs.appendFileSync(outp,JSON.stringify(rec)+'\n');
  console.log(f.id,rec.types.join('+'),'reported',rec.reported&&rec.reported.toExponential(2),'own rows',rec.maxRow!==undefined?rec.maxRow.toExponential(2):'-',rec.rows?rec.rows.map(q=>q.fails).join('/'):'',rec.skip||rec.err||rec.note||'',rec.totalSecs+'s');
}
