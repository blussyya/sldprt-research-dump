// Corpus scan for claims 2 and 3 (no resolve). For every edge of every online-sample part whose curve
// (as the reader keeps it: e.curve) is a trimmed SP_CURVE with two different vertices, and for every
// fin whose curve is a trimmed SP_CURVE, per end it records:
//   proj   main's curveProject(c, vertex): parameter and distance
//   seed   the changed copy's curveProject(c, vertex, trim end) with its pairing of trim ends to vertices
//   trim   distance from the paired trim end's point C(parm) to the vertex
//   mins   every local minimum of |C(t) - vertex| from an independent dense profile (4096 + 32 per
//          control point samples, golden-section refinement), so a wrong foot is seen as a wrong foot
// Curves on surfaces we can't evaluate without resolve (blends) are counted, not measured.
// Output: one JSON line per (edge or fin) to b1_scan.jsonl; a summary to stdout.
// node b1_scan.js [start] [count]
const R='/home/user/solidworks-converters',SEED='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),G2=require(SEED+'/src/geom/eval'),fs=require('fs'),path=require('path');
const root='/home/user/sldprt-research-dump/test files online';
const files=[];for(const y of fs.readdirSync(root).sort())if(fs.statSync(path.join(root,y)).isDirectory())for(const f of fs.readdirSync(path.join(root,y)).sort())if(/\.sldprt$/i.test(f))files.push(path.join(root,y,f));
const start=+(process.argv[2]||0),count=+(process.argv[3]||files.length);
const out=fs.createWriteStream(path.join(__dirname,process.argv[4]||'b1_scan.jsonl'),{flags:start?'a':'w'});
const t00=Date.now();let nFail=0,nParts=0;
function profile(c,p){
  const [a,b]=G.curveRange(c),K=4096+32*c.c2.ctrl.length,f=t=>G.dist(G.curvePoint(c,t),p),ds=new Float64Array(K+1);
  for(let i=0;i<=K;i++)ds[i]=f(a+(b-a)*i/K);
  const idx=[];for(let i=0;i<=K;i++){const l=i?ds[i-1]:Infinity,r=i<K?ds[i+1]:Infinity;if(ds[i]<=l&&ds[i]<=r)idx.push(i);}
  return idx.map(i=>{let lo=a+(b-a)*Math.max(0,i-1)/K,hi=a+(b-a)*Math.min(K,i+1)/K;
    for(let k=0;k<120;k++){const m1=lo+(hi-lo)*0.381966,m2=lo+(hi-lo)*0.618034;if(f(m1)<f(m2))hi=m2;else lo=m1;}
    const t=(lo+hi)/2;return {t,d:f(t)};}).sort((x,y)=>x.d-y.d).slice(0,8);
}
for(let fi=start;fi<Math.min(files.length,start+count);fi++){
  const file=files[fi],name=path.basename(file);let M;
  try{M=N.build(S.readBrep(fs.readFileSync(file)).parsed);}catch(err){nFail++;out.write(JSON.stringify({file:name,loadError:String(err.message).slice(0,120)})+'\n');continue;}
  nParts++;
  for(const e of M.edges.values()){
    if(!e.v||e.v[0]===null||e.v[1]===null||e.v[0]===e.v[1])continue;
    const p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p,vt=[M.vertices.get(e.v[0]).tolerance,M.vertices.get(e.v[1]).tolerance];
    const items=[{role:'edge',k:e.curve}];(e.pcurves||[]).forEach((pc,i)=>items.push({role:'fin'+i,face:pc.face,k:pc.curve}));
    for(const it of items){const k=it.k;if(!k||k.type!=='trimmed'||k.basis.type!=='spcurve')continue;
      if(it.role!=='edge'&&k===e.curve)continue;   // a tolerant edge's e.curve is its first fin: already done
      const c=k.basis,rec={file:name,edge:e.id,role:it.role,face:it.face,tolerant:e.tolerant,surf:c.surface.type,basisSurf:c.surface.basis&&c.surface.basis.type,
        nctrl:c.c2.ctrl.length,t0:k.t0,t1:k.t1,range:G.curveRange(c),edgeTol:e.tolerance,vtol:vt,sameSense:e.sameSense,vdist:G.dist(p0,p1)};
      try{G.curvePoint(c,k.t0);}catch(err){rec.skip=String(err.message).slice(0,60);out.write(JSON.stringify(rec)+'\n');continue;}
      try{
        const A=G.curvePoint(c,k.t0),B=G.curvePoint(c,k.t1);
        const straight=G.dist(A,p0)+G.dist(B,p1)<=G.dist(A,p1)+G.dist(B,p0);
        const s=straight?[k.t0,k.t1]:[k.t1,k.t0];rec.straight=straight;
        rec.ends=[p0,p1].map((p,j)=>{const pr=G.curveProject(c,p),sd=G2.curveProject(c,p,s[j]),tp=G.curvePoint(c,s[j]);
          const mins=profile(c,p);
          return {proj:{t:pr.t,d:pr.d},seed:{t:sd.t,d:sd.d},trim:{t:s[j],d:G.dist(tp,p)},mins:mins.map(m=>[m.t,m.d])};});
      }catch(err){rec.err=String(err.message).slice(0,100);}
      out.write(JSON.stringify(rec)+'\n');
    }
  }
  if(fi%10===0)console.error(fi,name.slice(0,40),((Date.now()-t00)/1000).toFixed(0)+'s');
}
out.end();console.error('parts',nParts,'load failures',nFail,'time',((Date.now()-t00)/1000).toFixed(0)+'s');
