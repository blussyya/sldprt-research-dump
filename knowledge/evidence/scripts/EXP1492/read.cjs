'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition');
const X=require(R+'/src/parasolid/xt'),B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
const T=1e-9;
const proof=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.native?.faces).map(r=>[r.h,r]));
function legacy(raw){
    const a=O.read(raw),sources={};
    for(const e of a.entries)
        if(e.type===2&&/^(?:Default|Config-[0-9]+-Body)$/.test(e.name))sources[e.name]=Buffer.from(a.stream(e));
    const p=P.legacyBody(sources);
    assert(p);
    const v=X.parse(Buffer.from(p.inner),true);
    assert(!v.error&&v.terminated&&v.consumed===v.total);
    return {M:B.build(v),parsed:v};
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
    return b;
}

for(const [group,root] of [['original',ORI],['net',NET]]) for(const f of fs.readdirSync(root,{recursive:true}).sort()){
if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),q=proof.get(h);
if(!q||q.group!==group)continue;
proof.delete(h);
const {M:m,parsed}=graph(raw,q);const N=new Map(parsed.nodes.map(n=>[n.index,n]));
for(const e of m.edges.values()){
let c=e.curve;while(c.type==='trimmed')c=c.basis;
if(c.type!=='intersection')continue;
const pair=c.surfaces.map(s=>s.type).sort().join('/');
if(pair!=='blendBound/cylinder'&&pair!=='blendBound/plane')continue;
const d=c.surfaces.find(s=>s.type==='blendBound'),o=c.surfaces.find(s=>s!==d);
const own=parsed.nodes.filter(x=>x.type===38&&x.values.node_id===c.node).filter(x=>x.values.surface.every((ptr,j)=>N.get(ptr)?.values.node_id===c.surfaces[j].node));
const r={h,group,code:q.code,config:q.sel.selected,edge:e.id,curve:c.node,pair,circular:d.blend?.spine?.type,join:own.length};
if(own.length!==1){console.log(JSON.stringify(r));continue;}
const ir=own[0], ss=ir.values.surface.map(x=>N.get(x));
const b=ss[c.surfaces.indexOf(d)],other=ss[c.surfaces.indexOf(o)];
const ord=N.get(b.values.blend);
const fi=m.faces.filter(f=>f.loops.some(l=>(l.coedges??[]).some(x=>x.edge===e.id)));
const {sub,dot,mul,norm}=G;
function signed(s,p){
 if(s.type==='plane')return dot(sub(p,s.p),s.n);
 if(s.type==='cylinder'){const d=sub(p,s.p);return norm(sub(d,mul(s.a,dot(d,s.a))))-s.r;}
 return null;
}
const selected=d.blend?.surfaces[b.values.boundary];
const material=ord?.values.blend_type==='R'&&d.blend.range.length===2&&
  Math.abs(d.blend.range[0])===Math.abs(d.blend.range[1])&&Math.abs(d.blend.range[0])>0;
const radius=material?Math.abs(d.blend.range[0]):null;
const compare=(pts)=>{
 const rr=pts.map(p=>signed(o,p)),ss=pts.map(p=>signed(selected,p));
 return {n:pts.length,match:rr.filter(x=>x!==null&&Math.abs(x)<=1e-9).length,
     max:Math.max(0,...rr.filter(x=>x!==null).map(Math.abs)),
     selectedComparable:ss.filter(x=>x!==null).length,
     selectedMatch:ss.filter(x=>x!==null&&Math.abs(x)<=1e-9).length};
};
const spine=d.blend?.spine;
const sc=material&&spine.type==='intersection'?spine.chart.map(p=>signed(o,p)):[];
const shoulders={n:sc.length,plus:sc.filter(x=>Math.abs(x-radius)<=1e-9).length,
 minus:sc.filter(x=>Math.abs(x+radius)<=1e-9).length,zero:sc.filter(x=>Math.abs(x)<=1e-9).length,
 worst:Math.max(0,...sc.map(x=>Math.abs(Math.abs(x)-radius)))};
const opIndex=ord?.values.surface?.indexOf(other.index)??-1;
const signScale=opIndex>=0?(other.values.sense==='-'?-1:1)*ord.values.range[opIndex]:null;
if(!(material&&opIndex>=0))continue;
const source=N.get(ord.values.spine);
let sn=source;
const wrappers=[];
while(sn?.name==='TRIMMED_CURVE'){
 const next=N.get(sn.values.basis_curve);
 if(!next||wrappers.includes(next.index))break;
 wrappers.push(sn.index);sn=next;
}
if(sn?.name!=='INTERSECTION'){console.log(JSON.stringify({...r,status:'spine not a validated intersection',source:source?.name,wrappers}));continue;}
const operands=sn.values.surface.map(x=>N.get(x));
const fields=x=>{
 const v=x.values;
 if(x.name==='PLANE')return {point:v.pvec,axis:v.normal,sense:v.sense};
 if(x.name==='CYLINDER')return {point:v.pvec,axis:v.axis,radius:v.radius,sense:v.sense};
 if(x.name==='OFFSET_SURF')return {basis:v.surface,d:v.offset,sense:v.sense};
 return {};
};
const rel=operands.map(x=>({index:x.index,type:x.name,id:x.values.node_id,data:fields(x)}));
console.log(JSON.stringify({...r,selector:b.values.boundary,otherOperand:opIndex,other:[other.index,other.name,fields(other)],expected:signScale,
  spine:[sn.index,sn.values.node_id],wrappers,operands:rel}));
}
}
