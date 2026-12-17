'use strict';
// EXP-665. Compare compact and wide records with the same stored geometry.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const xt=require(path.join(reader,'src/parasolid/xt.js'));
const {sections,streams}=require(path.join(reader,'src/parasolid/partition.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');

const omit=new Set(['node_id','section_node_id','owner','geometric_owner','attributes_groups','next','previous']);
const uses={
  38:['surface','chart','start','end'],56:['surface','spine','boundary','start','end'],59:['blend'],
  60:['surface'],67:['section'],68:['profile'],124:['nurbs','data'],125:['analytic_form','swept_form','spun_form','blend_form'],
  126:['bspline_vertices','u_knot_mult','v_knot_mult','u_knots','v_knots'],
  134:['nurbs','data'],135:['analytic_form'],136:['bspline_vertices','knot_mult','knots'],133:['basis_curve']
};
const vector=v=>v?.hvec?.map(x=>x.slice(0,3));
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex').slice(0,24);
const add=(obj,key,n=1)=>{obj[key]=(obj[key]??0)+n;};
function geom(live,start,seen=new Set()){
 if(!start)return null;
 if(seen.has(start))return ['cycle',start];
 const n=live.get(start),j=n?.type;
 if(!n?.values)return null;
 const next=new Set(seen);next.add(start);
 const p={};
 for(const [k,v] of Object.entries(n.values)){
  if(omit.has(k))continue;
  if(uses[j]?.includes(k))p[k]=Array.isArray(v)?v.map(a=>geom(live,a,next)):geom(live,v,next);
  else p[k]=k==='hvec'?vector(n.values):v;
 }
 return [j,Object.fromEntries(Object.entries(p).sort(([a],[b])=>a.localeCompare(b)))];
}
function parameterBits(x){const b=Buffer.alloc(8*x.length);x.forEach((v,k)=>b.writeDoubleLE(v,k*8));return b.toString('hex');}
const exists=new Set(),out=[],C={},group={};
for(const dir of ['test files new','test files original','test files online']){
 const base=path.join(root,dir);
 for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(path.join(base,rel)),sha=createHash('sha256').update(bytes).digest('hex'),d=sha.slice(0,8);
  if(exists.has(sha))continue;exists.add(sha);
  const mf=path.join(maps,sha+'.json.gz');if(!fs.existsSync(mf))continue;
  const m=JSON.parse(z.gunzipSync(fs.readFileSync(mf))), a=m.streams.filter(s=>s.parts.some(x=>x.kind==='deltas'&&x.wide));
  if(!a.length)continue;
  const all=streams(bytes), curr=group[m.version]??={};
  for(const s of a){
   const parts=sections(all[s.name],0).out;
   for(const [i,f] of parts.entries()){
    if(f.kind!=='deltas'||!s.parts[i]?.wide||!parts[i-1])continue;
    const base={bytes:Buffer.from(parts[i-1].body),parsed:xt.parse(parts[i-1].body,true)};
    if(base.parsed.error)continue;
    const observed=new Set(),W=new Map(),Wxyz=new Map(),S=new Map(), B={};
    function read(stage,live){
     const sharedGeometry=new Map();
     const sig=idx=>{
      if(!sharedGeometry.has(idx))sharedGeometry.set(idx,hash(geom(live,idx)));
      return sharedGeometry.get(idx);
     };
     for(const n of live.values()){
      if(n.type!==38)continue;
      const ids=n.values.surface, s0=ids.map(k=>live.get(k)?.type);
      const c=live.get(n.values.chart), h=c?.values?.hvec;
      if(h?.length<2||!h?.every(x=>x.length===3||x.length===11))continue;
      if(!Number.isFinite(c.values.base_parameter)||!Number.isFinite(c.values.base_scale))continue;
      const W11=h[0].length===11;
      if(!h.every(x=>x.length===h[0].length))continue;
      const xyz=parameterBits(h.flatMap(x=>x.slice(0,3))),xyzKey=hash(xyz), geometry=ids.map(sig);
      const chartKey=hash([xyzKey,parameterBits([c.values.base_parameter,c.values.base_scale]),geometry]);
      const idKey=chartKey+':'+n.index+':'+c.start+':'+W11;
      if(observed.has(idKey))continue;observed.add(idKey);
      if(W11){
       const signature=hash(h.map(x=>x.slice(3)));
       if(!W.has(chartKey))W.set(chartKey,new Map());
       W.get(chartKey).set(signature,[stage,c.index,n.index,h.length,s0,h.map(x=>x.slice(3))]);
       if(!Wxyz.has(xyzKey))Wxyz.set(xyzKey,new Set());
       Wxyz.get(xyzKey).add(chartKey);
       add(B,'uniqueWideUses');
      }else{
       const reversed=hash(parameterBits([...h].reverse().flatMap(x=>x.slice(0,3))));
       S.set(idKey,[chartKey,xyzKey,stage,c.index,n.index,h.length,s0,reversed]);
       add(B,'uniqueCompactUses');
      }
     }
    }
    read(null,new Map(base.parsed.nodes.map(n=>[n.index,n])));
    const result=delta(Buffer.from(f.body),base,xt,(stage,live)=>read(stage.id,live));
    if(result.error||Object.keys(result.mismatch??{}).length){add(C,'parseOrReferenceErrors');continue;}
    const rows=[];
    for(const [key,x,stage,c,n,points,surface,reversed] of S.values()){
     if(!Wxyz.has(x))continue;
     add(B,'sameOrderedXYZ');
     const candidates=W.get(key);
     if(!candidates){add(B,'differentSupportsOrHeader');continue;}
     add(B,'sameSupportsHeaderAndXYZ');
     if(reversed!==x)add(B,'reversedNonIdenticalXYZHasWideCandidate',Number(Wxyz.has(reversed)));
     if(candidates.size!==1){
      const choices=[...candidates.values()], q=choices[0][5];
      let parameterError=0,parametersKnown=true,uvError=0,uvWrappedError=0,tangentError=0,missingPattern=false;
      let wrapChanged=false;
      for(const y of choices.slice(1)){
       const v=y[5];
       for(let i=0;i<q.length;i++){
        const A=q[i],D=v[i];
        if(A[7]===null||D[7]===null)parametersKnown=false;
        else parameterError=Math.max(parameterError,Math.abs(A[7]-D[7]));
        tangentError=Math.max(tangentError,Math.hypot(...[4,5,6].map(k=>A[k]-D[k])));
        for(let j=0;j<4;j++){
         if(A[j]===null||D[j]===null){if((A[j]===null)!==(D[j]===null))missingPattern=true;continue;}
         const raw=Math.abs(A[j]-D[j]);uvError=Math.max(raw,uvError);
         const t=surface[j%2],p=j<=1&&[51,52,53,54].includes(t)||j>1&&t===54;
         const rem=p?Math.abs(raw-Math.round(raw/(2*Math.PI))*2*Math.PI):raw;
         uvWrappedError=Math.max(rem,uvWrappedError);
         if(p&&raw-rem>1e-10)wrapChanged=true;
        }
       }
      }
      add(B,'competingWideColumns');
      add(B,'ambiguousMissingUV',Number(missingPattern));
      add(B,'ambiguousPeriodicUV',Number(wrapChanged));
      add(B,'ambiguousSameUVWhenWrapped',Number(!missingPattern&&uvWrappedError<=1e-10));
      add(B,'ambiguousSameTangents',Number(tangentError<=1e-10));
      add(B,'ambiguousParameterAgreement',Number(parametersKnown&&parameterError<=1e-12));
      add(B,'parameterPointsDespiteUVChoices',parametersKnown&&parameterError<=1e-12?points:0);
      add(B,'ambiguousParameterExactlyEqual',Number(parametersKnown&&parameterError===0));
      rows.push([stage,c,n,points,surface,'competing',choices.map(x=>x.slice(0,5)),
        {parameterError,parametersKnown,uvError,uvWrappedError,tangentError,missingPattern,wrapChanged}]);
      continue;
     }
     const [y]=candidates.values();
     add(B,'uniqueColumnTransfer');add(B,'pointsTransferred',points);
     add(B,'fromDifferentNativeObject',Number(y[2]!==n||y[1]!==c));
     add(B,'fromDifferentState',Number(stage!==y[0]));
     add(B,'typePair.'+surface.join('/'));
     rows.push([stage,c,n,points,surface,'unique',y.slice(0,5)]);
    }
    for(const q of [C,curr])for(const [k,n] of Object.entries(B))add(q,k,n);
    if(rows.length)out.push([d,s.id,m.version,i,rows]);
   }
  }
 }
}
console.log(JSON.stringify({counts:C,byCode:group,records:out.sort()},null,2));
