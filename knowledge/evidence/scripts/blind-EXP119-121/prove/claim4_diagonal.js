// Claim 4: SP_CURVE edges on blends that cross the blend diagonally, and fitting them from another fin.
// Phase 1 (cheap): every edge whose own curve is an SP_CURVE on a blend; the 2D curve's u and v spans
//   (reanchor has a branch only for uSpan < 1e-3 = one section, or vSpan < 1e-3 = one contact); its fins.
// Phase 2: for the edges with neither branch, and the named edges: fit from each SP_CURVE fin on a surface
//   that is not a blend (or an offset of one) with the converter (Fit.edgeCurve on the fin's SP_CURVE),
//   then check the result myself: at 201 points the distance to the fin's exact curve (G.curveProject on
//   the SP_CURVE, dense samples + Newton on the exact surface) and to the fin's surface; at 17 points the
//   blend's pipe residual (exactblend.js); the ends against the vertices.
//   Control: the same checks on the fit moved 1e-8 m along the fin surface's normal must read 1e-8.
// Phase 3: where the two ends sit on the blend (angle fraction, spine length between their sections),
//   to show the ends are on different sections and not on one contact. Time budget.
// usage: node claim4_diagonal.js <conv dir> <out.json> [phase 3 seconds]
const dir=require('path').resolve(process.argv[2]),out=process.argv[3],budget3=+(process.argv[4]||150);
const S=require(dir+'/src'),N=require(dir+'/src/brep/native'),G=require(dir+'/src/geom/eval'),Fit=require(dir+'/src/brep/fit'),fs=require('fs');
const X=require('./exactblend')(G);
const file='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
const base=c=>c&&c.type==='trimmed'?c.basis:c;
const spOf=b=>b.spine.type==='trimmed'?b.spine.basis:b.spine;
const nestedOf=b=>b.surfaces.some(blendish)||(spOf(b).surfaces||[]).some(blendish);
const spans=c2=>{const [d,z]=G.curveRange(c2),us=[],vs=[];for(let i=0;i<=24;i++){const q=G.curvePoint(c2,d+(z-d)*i/24);us.push(q[0]);vs.push(q[1]);}
  return {uSpan:Math.max(...us)-Math.min(...us),vSpan:Math.max(...vs)-Math.min(...vs),uv0:[us[0],vs[0]],uv1:[us[24],vs[24]]};};
const named=[1171,11067,11272,1192,1232,1206,11862];
const rows=[];
for(const e of M.edges.values()){const c=base(e.curve);if(!c||c.type!=='spcurve'||c.surface.type!=='blend'||!e.v)continue;
  const sp=spans(c.c2),row={edge:e.id,blend:c.surface.node,nested:nestedOf(c.surface),tolerant:e.tolerant,tolerance:e.tolerance,...sp,
    fins:(e.pcurves||[]).map(pc=>{const k=base(pc.curve);return {face:pc.face,type:k.type,surf:k.surface?k.surface.type+(k.surface.node||''):null,blendish:k.surface?blendish(k.surface):null,own:k===c};})};
  row.reanchorBranch=sp.uSpan<1e-3?'section':sp.vSpan<1e-3?'contact':'none';
  row.exactFin=row.fins.some(f=>f.type==='spcurve'&&!f.blendish);
  rows.push(row);}
const cnt={};for(const r of rows)cnt[r.reanchorBranch]=(cnt[r.reanchorBranch]||0)+1;
console.log('SP_CURVE edges on blends',rows.length,'by reanchor branch',JSON.stringify(cnt));
const focus=rows.filter(r=>r.reanchorBranch==='none'||named.includes(r.edge));
for(const r of focus)console.log('edge',r.edge,'blend',r.blend,'nested',r.nested,'branch',r.reanchorBranch,'uSpan',r.uSpan.toExponential(2),'vSpan',r.vSpan.toExponential(2),
  'uv ends',r.uv0.map(x=>x.toFixed(5)).join(',')+' -> '+r.uv1.map(x=>x.toFixed(5)).join(','),'tol',r.tolerance,'fins',r.fins.map(f=>f.face+':'+f.type+'/'+f.surf+(f.blendish?'(blendish)':'')+(f.own?'(own)':'')).join(' '));
console.log('"none" edges with an exact SP_CURVE fin:',focus.filter(r=>r.reanchorBranch==='none'&&r.exactFin).map(r=>r.edge).join(','),'| without:',focus.filter(r=>r.reanchorBranch==='none'&&!r.exactFin).map(r=>r.edge).join(','));
// the named edges that are not SP_CURVEs on a blend: what they are
const desc=s=>s?s.type+(s.node||'')+(s.type==='offset'?'('+desc(s.basis)+')':''):'null';
for(const id of named){if(rows.some(r=>r.edge===id))continue;const e=M.edges.get(id),c=base(e.curve);
  console.log('named edge',id,'is not an SP_CURVE on a blend: curve',e.curve.type,c.type,c.surface?'on '+desc(c.surface):'',c.surfaces?'surfaces '+c.surfaces.map(desc).join(' x '):'','tolerant',e.tolerant,'tol',e.tolerance,
    'fins',(e.pcurves||[]).map(pc=>{const k=base(pc.curve);return pc.face+':'+k.type+'/'+(k.surface?desc(k.surface):'')+(k.surface&&blendish(k.surface)?'(blendish)':'');}).join(' '),
    'faces',M.faces.filter(f=>f.loops.some(l=>l.coedges.some(co=>co.edge===id))).map(f=>f.id+':'+desc(f.surface)).join(' '));}
fs.writeFileSync(out,JSON.stringify(rows));
// Phase 2
function footer(surf){let near=null;return P=>{let r=G.surfaceInverse(surf,P,near),e=G.surfaceEval(surf,r.u,r.v),n=G.unit(G.cross(e.du,e.dv));
  if(G.norm(G.sub(G.sub(P,e.p),G.mul(n,G.dot(G.sub(P,e.p),n))))>1e-10){r=G.surfaceInverse(surf,P,null);e=G.surfaceEval(surf,r.u,r.v);n=G.unit(G.cross(e.du,e.dv));}
  near={u:r.u,v:r.v};return {q:e.p,n};};}
function check(curve,t0,t1,fin,blend,shift,nPipe){
  let maxFin=0,maxSurf=0,maxPipe=0;const ft=footer(fin.surface);
  for(let k=0;k<=200;k++){let P=G.curvePoint(curve,t0+(t1-t0)*k/200);
    if(shift){const f=ft(P);P=G.add(P,G.mul(f.n,shift));}
    maxFin=Math.max(maxFin,G.curveProject(fin,P).d);maxSurf=Math.max(maxSurf,G.dist(P,ft(P).q));
    if(nPipe&&k%Math.round(200/nPipe)===0)maxPipe=Math.max(maxPipe,Math.abs(X.frac(blend,P).pipe));}
  return {toFinCurve:maxFin,toFinSurface:maxSurf,blendPipe:nPipe?maxPipe:null};
}
let controlDone=false;
for(const row of focus){
  const e=M.edges.get(row.edge),blend=base(e.curve).surface,p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p;
  const fo={tolerance:1e-8,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance||0)};
  row.vertexTol=fo.vertexTolerance;row.finFits=[];
  for(const pc of e.pcurves||[]){const k=base(pc.curve);if(k.type!=='spcurve'||blendish(k.surface))continue;
    const t=Date.now();
    try{const r=Fit.edgeCurve(e,k,p0,p1,fo),chk=check(r.curve,r.t0,r.t1,k,blend,0,row.nested?4:16);
      const ends=[G.dist(G.curvePoint(r.curve,r.t0),p0),G.dist(G.curvePoint(r.curve,r.t1),p1)];
      const ent={face:pc.face,surf:k.surface.type+(k.surface.node||''),fitError:r.error,ms:Date.now()-t,...chk,endsToVertices:ends};
      if(!controlDone){ent.control_moved1e8=check(r.curve,r.t0,r.t1,k,blend,1e-8,0);controlDone=true;}
      row.finFits.push(ent);
    }catch(err){row.finFits.push({face:pc.face,error:err.message});}
    console.log('fin fit edge',row.edge,JSON.stringify(row.finFits[row.finFits.length-1]));}
  fs.writeFileSync(out,JSON.stringify(rows));
}
// Phase 3
const t3=Date.now();
for(const row of focus.slice().sort((a,b)=>a.nested-b.nested)){if((Date.now()-t3)/1000>budget3){row.endsSkipped=true;continue;}
  const e=M.edges.get(row.edge),b=base(e.curve).surface,p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p;
  try{const f0=X.frac(b,p0),f1=X.frac(b,p1),L=X.arcLength(b,p0,p1,1e-4);
    row.ends={f:[f0.f,f1.f],pipe:[f0.pipe,f1.pipe],sectionGap:L.s,sErr:L.err,chord:G.dist(p0,p1)};
    const onContact=f=>Math.min(Math.abs(f),Math.abs(1-f))<1e-4;
    row.diagonal=Math.abs(L.s)>1e-5&&!(onContact(f0.f)&&onContact(f1.f)&&Math.abs(f0.f-f1.f)<1e-4);
  }catch(err){row.endsError=err.message;}
  console.log('ends edge',row.edge,'blend',row.blend,row.ends?('frac '+row.ends.f.map(x=>x.toFixed(5)).join(',')+' pipe '+row.ends.pipe.map(x=>x.toExponential(1)).join(',')+' spine gap '+row.ends.sectionGap.toExponential(3)+' chord '+row.ends.chord.toExponential(3)+' diagonal '+row.diagonal):row.endsError);
  fs.writeFileSync(out,JSON.stringify(rows));
}
console.log('done');
