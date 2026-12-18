'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {execFileSync}=require('node:child_process'),{createHash}=require('node:crypto');
const {owner}=require('../EXP812/check_native_stop_fillet.cjs');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const dist=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
const dot=(a,b)=>a.reduce((v,n,i)=>v+n*b[i],0);
const same=(a,b)=>a.every((v,i)=>Object.is(v,b[i]));

function witnesses(M,F,Q){
 const hit=[];
 for(const f of F){
  const S=f.surface;
  if(S.type!=='cone'||dot(S.a,Q.axis)<1-A||Math.abs(S.angle-Q.halfAngle)>A)continue;
  const apex=S.p.map((v,i)=>v-S.a[i]*S.r/Math.tan(S.angle));
  if(dist(apex,Q.apex)>T||f.loops.length!==2)continue;
  const tip=f.loops.filter(L=>L.coedges.length===0&&L.vertex);
  const rim=f.loops.filter(L=>L.coedges.length===1);
  if(tip.length!==1||rim.length!==1)continue;
  const v=M.vertices.get(tip[0].vertex)?.p;
  if(!v||dist(v,Q.apex)>T)continue;
  const [{edge}]=rim[0].coedges,e=M.edges.get(edge);
  let C=e?.curve;
  while(C?.type==='trimmed')C=C.basis;
  if(C?.type!=='circle'||Math.abs(dot(C.n,Q.axis))<1-A||
     dist(C.c,Q.base)>T||Math.abs(C.r-Q.radius)>T||e.v?.some(Boolean))continue;
  const B=F.filter(g=>g.id!==f.id&&g.loops.some(L=>L.coedges.some(a=>a.edge===edge)));
  if(B.length!==1||B[0].surface.type!=='cylinder')continue;
  const [b]=B,D=b.surface;
  if(Math.abs(D.r-C.r)>T||Math.abs(dot(D.a,Q.axis))<1-A)continue;
  const P=D.p.map((v,i)=>v-Q.base[i]),al=dot(P,Q.axis);
  const radial=Math.hypot(...P.map((v,i)=>v-al*Q.axis[i]));
  if(radial>T)continue;
  hit.push({face:f.id,rim:edge,apex:tip[0].vertex,bore:b.id,halfAngleErrorRad:Math.abs(S.angle-Q.halfAngle),
            maxMetres:Math.max(dist(apex,Q.apex),dist(v,Q.apex),dist(C.c,Q.base),Math.abs(C.r-Q.radius),radial),
            exactTip:same(v,Q.apex),exactRim:same(C.c,Q.base)&&Object.is(C.r,Q.radius)});
 }
 return hit;
}

function main(root,maps,reader){
 const D=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_legacy_revolution.py'),root,maps,'-'],{maxBuffer:16777216}));
 const XT=require(p.join(reader,'src/parasolid/xt.js'));
 const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
 const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
 const {build}=require(p.join(reader,'src/brep/native.js'));
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,D.file+'.json.gz'))));
 const want=new Map();
 for(const c of D.cases){
  if(!want.has(c.stream))want.set(c.stream,[]);
  want.get(c.stream).push(c);
 }
 let found=false;
 for(const folder of ['test files original','test files new','test files online']){
  const dir=p.join(root,folder);
  for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
   if(found||!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
   const raw=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(raw).digest('hex');
   if(h!==D.file)continue;
   found=true;
   const all=streams(raw),out=[];
   for(const [stream,pred] of want){
    const s=map.streams[stream],native=all[s.name.replace(/-ResolvedFeatures$/,'-Partition')];
    if(!native){
     for(const v of pred)out.push({stream,feature:v.feature,missingPartition:true});
     continue;
    }
    const R=sections(native,0);
    if(R.error)throw Error('bad native partition framing');
    const results=Object.fromEntries(pred.map(v=>[v.feature,{feature:v.feature,stream,owning:0,match:[],ctrlMatches:0}]));
    const visit=(state,parsed)=>{
     const a=owner(parsed);
     const active=[...a.values()].filter(x=>x.ATOM_ID_2001&&results[x.LAST_BODY_MODIFYING_FEATURE_ID]);
     if(!active.length)return;
     if(topology(parsed).errors.length)throw Error('native topology is open at checked state');
     const M=build(parsed);
     for(const v of pred){
      const ids=[...a].filter(([i,x])=>x.ATOM_ID_2001&&x.LAST_BODY_MODIFYING_FEATURE_ID===v.feature);
      for(const [i,x] of ids){
       const F=M.faces.filter(f=>f.body===i);
       const c=results[v.feature];
       c.owning++;
       const H=witnesses(M,F,v);
       if(H.length>1)throw Error('nonunique witness');
       if(H.length)c.match.push({state,atom:x.ATOM_ID_2001,...H[0]});
       const shifted=q=>[q[0]+1e-6,q[1],q[2]];
       for(const alt of [{...v,apex:shifted(v.apex),base:shifted(v.base)},
                          {...v,radius:v.radius+1e-6},{...v,axis:v.axis.map(x=>-x)}]){
        c.ctrlMatches+=witnesses(M,F,alt).length;
       }
      }
     }
    };
    for(const [i,u] of R.out.entries()){
     if(u.kind!=='partition')continue;
     const d=R.out[i+1],bytes=Buffer.from(u.body),parsed=XT.parse(bytes,true);
     if(parsed.error)throw Error('native parser stopped at checked configuration');
     visit('saved:'+i,parsed);
     if(d?.kind!=='deltas')continue;
     const t=delta(Buffer.from(d.body),{bytes,parsed},XT,(g,live)=>visit(g.id,{...parsed,nodes:[...live.values()]}));
     if(t.error||Object.keys(t.mismatch??{}).length)throw Error('native history did not close: '+JSON.stringify({error:t.error,mismatch:t.mismatch}));
    }
    out.push(...Object.values(results));
   }
   const totals={cases:out.length,withoutPartition:0,withoutOwner:0,partiallyMatched:0,matched:0,ownedStates:0,
                 matchedStates:0,controlMatches:0,maxMetres:0,maxRadians:0,tipBitExact:0,rimBitExact:0};
   for(const q of out){
    if(q.missingPartition){totals.withoutPartition++;continue;}
    if(!q.owning){totals.withoutOwner++;continue;}
    if(q.match.length!==q.owning)totals.partiallyMatched++;
    else totals.matched++;
    totals.ownedStates+=q.owning;
    totals.matchedStates+=q.match.length;
    totals.controlMatches+=q.ctrlMatches;
    for(const w of q.match){
     totals.maxMetres=Math.max(totals.maxMetres,w.maxMetres);
     totals.maxRadians=Math.max(totals.maxRadians,w.halfAngleErrorRad);
     totals.tipBitExact+=Boolean(w.exactTip);
     totals.rimBitExact+=Boolean(w.exactRim);
    }
   }
   if(!totals.matchedStates||totals.controlMatches)throw Error('missing witness or non-discriminating comparison');
   console.log(JSON.stringify({totals,cases:out}));
  }
 }
 if(!found)throw Error('missing expected fixture');
}

if(require.main===module)main(...process.argv.slice(2).map(x=>p.resolve(x)));
