// Claim 3 on blend 15483, measured with my exact evaluator only (no stand-in spine: claim3_probe.js found
// the stand-in reads 4.9e-8 m where the exact spine reads 1.1e-9 m, near spine t = 0.024).
// The four contact edges (2D v constant at 0 or 1), refitted with 32426cb (vertex-nearest boundary, own
// face's fit) and with the fit.js before it (2D v names the boundary). At 17 samples per edge (and the
// sample where claim3_rows.js read worst): distance to the nearer exact contact point and pipe residual.
// For the edges on support 0's side, also the distance to support 0's surface (offset15507).
// Caveat found after the run: maxToExactContact is the distance to the NEARER contact. The old reanchor's
// curve runs along the other contact line, which is also a contact, so its 'old' numbers here miss the
// error; claim23_multiface.js shows it (2.43e-3 m fit error, 1.5e-3 m from the neighbour face, angle
// fraction 0..1). The 'new' curves stay on their vertices' side (fraction 0..0 or 1..1 there), so their
// numbers are the distance to the right contact.
// usage: node claim3_exact.js <out.json>
const P='/home/user/sldprt-research-dump/knowledge/evidence/scripts/blind-EXP119-121/prove/',out=process.argv[2];
const S=require(P+'conv-32426cb/src'),N=require(P+'conv-32426cb/src/brep/native'),G=require(P+'conv-32426cb/src/geom/eval'),Fit=require(P+'conv-32426cb/src/brep/fit'),FitOld=require(P+'conv-ab2214a/src/brep/fit'),fs=require('fs');
const X=require('./exactblend')(G);
const M=N.build(S.readBrep(fs.readFileSync('/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt')).parsed);
const faces=M.faces.filter(f=>f.surface.node===15483),s=faces[0].surface,base=c=>c&&c.type==='trimmed'?c.basis:c,res={edges:[]};
const fits={};for(const f of faces)fits[f.id]=Fit.blendSurface(s,f,M,{tolerance:1e-8}).surface;
const worstK={11178:43,11180:0,11196:198,11197:198};
const sup0=s.surfaces[0];let near=null;
const toSup0=Q=>{let r=G.surfaceInverse(sup0,Q,near),e=G.surfaceEval(sup0,r.u,r.v);near={u:r.u,v:r.v};return G.dist(Q,e.p);};
for(const f of faces)for(const l of f.loops)for(const co of l.coedges){const e=M.edges.get(co.edge),c=base(e.curve);if(!c||c.type!=='spcurve'||c.surface!==s||!e.v)continue;
  const vs=c.c2.ctrl.map(z=>z[1]);if(Math.max(...vs)-Math.min(...vs)>1e-3)continue;
  const p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p,fo={tolerance:1e-8,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance||0)};
  const ent={edge:e.id,face:f.id,v2d:vs[0]};
  for(const [name,F] of [['new',Fit],['old',FitOld]]){const r=F.edgeCurve(e,{...c,surface:fits[f.id]},p0,p1,fo);
    const ks=name==='new'?[...Array.from({length:17},(_,i)=>i/16),worstK[e.id]/200]:[0,0.5,1];let cont=0,pipe=0,sup=0,at=null;
    for(const k of ks){const Q=G.curvePoint(r.curve,r.t0+(r.t1-r.t0)*k),fr=X.frac(s,Q),d=Math.min(fr.dP1,fr.dP2);if(d>cont){cont=d;at=k;}pipe=Math.max(pipe,Math.abs(fr.pipe));if(fr.dP1<fr.dP2)sup=Math.max(sup,toSup0(Q));}
    ent[name]={fitError:r.error,maxToExactContact:cont,at,pipe,toSupport0Surface:sup,samples:ks.length};}
  const vo=[p0,p1].map(q=>{const fr=X.frac(s,q);return Math.min(fr.dP1,fr.dP2);});ent.vertexOffContact=vo;ent.vertexTol=e.v.map(v=>M.vertices.get(v).tolerance);
  res.edges.push(ent);console.log(JSON.stringify(ent));fs.writeFileSync(out,JSON.stringify(res));}
