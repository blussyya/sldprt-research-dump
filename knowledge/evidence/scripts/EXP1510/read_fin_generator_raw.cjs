'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition');
const X=require(R+'/src/parasolid/xt'),B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
const proof=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.native?.faces).map(r=>[r.h,r]));
function legacy(raw){
    const a=O.read(raw),sources={};
    for(const e of a.entries)
        if(e.type===2&&/^(?:Default|Config-[0-9]+-Body)$/.test(e.name))sources[e.name]=Buffer.from(a.stream(e));
    const p=P.legacyBody(sources);
    assert(p);
    const v=X.parse(Buffer.from(p.inner),true);
    assert(!v.error&&v.terminated&&v.consumed===v.total);
    return {M:B.build(v),parsed:v,primary:Infinity};
}
function graph(raw,q){
    if(q.sel.selected===null)return legacy(raw);
    const a=L.archive(raw);
    const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
    const A={...a,names:a.names.filter(n=>safe.test(n)),
        read(n){assert(safe.test(n));return a.read(n);}};
    const r=L.sourceRows(A,{ids:[q.sel.selected]},false).get(q.sel.selected);
    const b=L.graphSections(r,'native');
    assert(b&&b.M.faces.length===q.native.faces);
    return {...b,primary:r.primary[0]?.parsed?.nodes.reduce((m,x)=>Math.max(m,x.index),0)??0};

}
const out=[];
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const number=x=>Number.isFinite(x)?x:null;
function loopMember(N,l,p){
 const s=N.get(l)?.values.fin;if(!s)return false;
 const seen=new Set();let u=s;
 while(u&&!seen.has(u)){
  if(u===p)return true;
  seen.add(u);u=N.get(u)?.values.forward;
 }
 return false;
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;proof.delete(h);
 const {M,parsed,primary}=graph(raw,q),N=new Map(parsed.nodes.map(n=>[n.index,n])),hidden=new Set(parsed.hidden??[]);
 const rawEdges=parsed.nodes.filter(n=>n.type===16&&!hidden.has(n.values.owner));
 const e0=[...M.edges.values()];assert.equal(rawEdges.length,e0.length);
 for(const [k,n]of rawEdges.entries()){
  const e=e0[k],x=n.values;
  assert.equal(e.tolerant,!x.curve);
  if(x.curve)continue;
  const plus=N.get(x.fin),minus=N.get(plus?.values.other);
  assert(plus?.type===17&&minus?.type===17&&plus.values.edge===n.index&&minus.values.edge===n.index&&minus.values.other===plus.index);
  assert(plus.values.sense==='+'&&minus.values.sense==='-');
  const fins=[plus,minus].map(f=>{
   const v=f.values,c=N.get(v.curve),face=N.get(N.get(v.loop)?.values.face),support=N.get(face?.values.surface);
   let b=c, wrappers=[];
   while(b?.name==='TRIMMED_CURVE'){wrappers.push(b);b=N.get(b.values.basis_curve);}
   if(v.loop)assert(face?.type===14&&loopMember(N,v.loop,f.index));
   const nv=N.get(v.vertex);
   const i2=N.get(N.get(b?.values.b_curve)?.values.nurbs);
   return {index:f.index,loop:v.loop,face:face?.values.node_id??null,faceType:support?.name??null,vertex:nv?.values.node_id??null,
      vertexTol:number(nv?.values.tolerance),rawCurve:c?.index??null,type:b?.name??null,rawSameSurface:b?.name==='SP_CURVE'?b.values.surface===support?.index:null,
      curveSense:c?.values.sense??null,basisSense:b?.values.sense??null,finSense:v.sense,
      wraps:wrappers.map(n=>[n.index,number(n.values.parm_1),number(n.values.parm_2)]),
      uvDim:i2?.values.vertex_dim??null,rawSPtol:number(b?.values.tolerance_to_original),basis:b?.index??null};
  });
  const ff=fins.filter(x=>x.rawCurve!==null&&x.loop);
  assert.equal(e.pcurves.length,ff.length);
  for(const [t,r]of e.pcurves.entries()){
   const f=ff[t],c=r.curve;
   assert.equal(r.sameSense,(f.curveSense==='-'?-1:1)*(c.basisSense||1)*(f.finSense==='-'?-1:1)>0);
  }
  let sameDefinition=false,planeControl=false,endCheck=null,inputs=null;
  if(e.pcurves.length===2){
   const [a,b]=e.pcurves;
   const a0=a.curve,b0=b.curve,ac=a0.type==='trimmed'?a0.basis:a0,bc=b0.type==='trimmed'?b0.basis:b0;
   const ar=a0.type==='trimmed'?[a0.t0,a0.t1]:null,br=b0.type==='trimmed'?[b0.t0,b0.t1]:null;
   sameDefinition=ff[0].basis===ff[1].basis&&a.sameSense===b.sameSense&&eq(ar,br);
   if(ar&&br&&ac.type==='spcurve'&&bc.type==='spcurve'&&['plane','cylinder'].includes(ac.surface.type)&&['plane','cylinder'].includes(bc.surface.type)&&(ac.surface.type==='cylinder'||bc.surface.type==='cylinder')&&ff.every(x=>x.rawSameSurface)){
    const av=ac.c2,bv=bc.c2,orient=(r,s)=>s?r:r.slice().reverse();
    const ax=av.ctrl.map(p=>G.surfaceEval(ac.surface,p[0],p[1]).p),bx=bv.ctrl.map(p=>G.surfaceEval(bc.surface,p[0],p[1]).p);
    planeControl=a.sameSense===b.sameSense&&eq(ar,br)&&av.degree===bv.degree&&eq(av.knots,bv.knots)&&eq(av.weights,bv.weights)&&eq(ax,bx);
    inputs=ff.map((f,k)=>{
     const sp=N.get(f.basis),pl=N.get(sp.values.surface).values;
     const nc=N.get(N.get(sp.values.b_curve).values.nurbs).values;
     const vertices=N.get(nc.bspline_vertices).values.vertices;
     const knots=N.get(nc.knots).values.knots,mult=N.get(nc.knot_mult).values.mult;
     return {type:sp.values.surface&&N.get(sp.values.surface).name,origin:pl.pvec,n:pl.normal??pl.axis,x:pl.x_axis,radius:pl.radius??null,verts:vertices,knots,mult,degree:nc.degree,nverts:nc.n_vertices,dim:nc.vertex_dim,rational:nc.rational,cut:orient(k?br:ar,k?b.sameSense:a.sameSense)};
    });
    const ED=e.v?.map(i=>M.vertices.get(i)?.p);
    if(ED?.every(Boolean)){
     const points=(c,r,s)=>orient(r,s).map(t=>G.curvePoint(c,t));
     const aa=points(ac,ar,a.sameSense),bb=points(bc,br,b.sameSense);
     endCheck=[Math.max(G.dist(aa[0],ED[0]),G.dist(aa[1],ED[1]),G.dist(bb[0],ED[0]),G.dist(bb[1],ED[1])),Math.max(G.dist(aa[0],bb[0]),G.dist(aa[1],bb[1]))];
    }
   }
  }
  const owner=N.get(x.owner)?.values;
  if(endCheck)out.push({h,g:group,c:q.code,cfg:q.sel.selected,id:x.node_id,raw:n.index,primary:n.index<=primary,
      edgeTol:number(x.tolerance),bodyRes:number(owner?.res_linear),fins,sameDefinition,planeControl,endCheck,inputs});
 }
}
assert.equal(proof.size,0);
console.log(JSON.stringify(out));



