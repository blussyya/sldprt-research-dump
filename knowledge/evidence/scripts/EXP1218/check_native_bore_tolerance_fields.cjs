'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,intervals]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const W=new Map(),tallies=new Map(),counts={},rows=[],aliases=new Map();
const bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
for(const q of JSON.parse(fs.readFileSync(intervals,'utf8')).cases){
  const b=q.intervals.filter(([step,minimum,lo,hi])=>step===1&&(minimum===12||minimum===24)&&hi>lo);
  if(!W.has(q.part))W.set(q.part,[]);
  W.get(q.part).push({...q,b});
}
function typedName(N,n){
  const name=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!name)return 'unnamed';
  if(/^(?:SW_[A-Z0-9_]+|[A-Z][A-Z0-9_]*_2001)$/.test(name)&&name.length<80)return name;
  if(!aliases.has(name))aliases.set(name,'other'+(aliases.size+1));
  return aliases.get(name);
}
function audit(q,parsed){
  const N=new Map(parsed.nodes.map(n=>[n.index,n]));
  const b=N.get(q.body);
  if(b?.name!=='BODY')return null;
  let m;try{m=build(parsed);}catch{return null;}
  const faces=m.faces.filter(f=>f.body===q.body);
  if(!faces.length)return null;
  const caseId=[q.part,q.partition,q.body,q.writer].join(':');
  const faceNodes=new Set(parsed.nodes.filter(f=>f.type===14&&[f.values.shell,f.values.front_shell]
    .some(i=>N.get(i)?.values.body===q.body)).map(f=>f.index));
  const shells=new Set(faces.flatMap(f=>[f.shell,f.frontShell]).filter(x=>x));
  const regions=new Set([...shells].map(i=>N.get(i)?.values.region).filter(x=>x));
  const edges=new Set(faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge))));
  const ids=new Set([...m.edges.values()].filter(e=>edges.has(e.id)).flatMap(e=>e.v??[]));
  const contour=new Map(),settings=new Map();
  function field(m,k,v){
    if(typeof v!=='number'||!Number.isFinite(v)||v<=0)return;
    if(!m.has(k))m.set(k,new Set());
    m.get(k).add(v);
  }
  for(const [i,v]of m.vertices)if(ids.has(i))field(contour,'vertexTolerance',v.tolerance);
  for(const i of edges)field(contour,'edgeTolerance',m.edges.get(i).tolerance);
  const scope=n=>n.values.owner===q.body?'body':shells.has(n.values.owner)?'shell':regions.has(n.values.owner)?'region':faceNodes.has(n.values.owner)?'face':null;
  for(const n of parsed.nodes){
    if(n.type!==81)continue;
    const k=scope(n);
    if(!k)continue;
    const label=typedName(N,n);
    const owner=N.get(n.values.owner);
    for(const [i,x]of (n.values.fields??[]).entries()){
      const node=N.get(x);
      if(!node||!node.name.includes('REAL'))continue;
      const v=node.values?.values;
      if(!v||typeof v[Symbol.iterator]!=='function')continue;
      for(const [j,y]of [...v].entries())field(settings,[k,label,node.name,i,j].join('/'),y);
    }
    if(owner?.values?.tolerance)field(contour,k+'OwnerTolerance',owner.values.tolerance);
  }
  const hit=(v,diag)=>q.b.some(([, ,lo,hi])=>lo<=v*diag&&v*diag<hi);
  const row={caseId,faceCount:faces.length,attributeSlots:settings.size,fits:[],geometryFits:[],attributeMulti:0};
  for(const [key,values]of settings){
    if(values.size!==1){row.attributeMulti++;continue;}
    const [v]=values;
    for(const [tag,D]of [['metres',1],['millimetres',0.001],['diagonalFraction',q.source?.diagonalMetres]]){
      if(!D)continue;
      const label=key+'/'+tag;
      if(!tallies.has(label))tallies.set(label,{seen:0,fit:0});
      const t=tallies.get(label);t.seen++;
      if(hit(v,D)){t.fit++;row.fits.push(label);}
    }
  }
  for(const [k,values]of contour){
    const V=[...values],x=Math.min(...V),y=Math.max(...V);
    if(hit(x,1))row.geometryFits.push([k,'min']);
    if(hit(y,1))row.geometryFits.push([k,'max']);
  }
  return row;
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex').slice(0,8);
  const cases=W.get(h);if(!cases)continue;
  W.delete(h);
  const streams=Object.fromEntries(Object.entries(P.streams(raw,codec)).filter(([k])=>
    !/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  for(const q of cases){
    const S=streams[q.partition];
    if(!S){bump('missingPartition');continue;}
    const head=P.sections(S,0,codec).out.find(s=>s.kind==='partition');
    if(!head){bump('missingPartitionHead');continue;}
    const parsed=XT.parse(head.body,true);
    if(parsed.error){bump('unreadablePartition');continue;}
    const R=audit(q,parsed);
    if(!R){bump('missingNativeBody');continue;}
    bump('checkedBodies');
    bump('bodiesWithRealAttribute',+(R.attributeSlots>0));
    bump('anyAttributeFit',+(R.fits.length>0));
    bump('anyToleranceFit',+(R.geometryFits.length>0));
    rows.push(R);
  }
}
if(W.size)throw Error('fixture missing');
rows.sort((a,b)=>a.caseId.localeCompare(b.caseId));
const summary=[...tallies].sort((a,b)=>b[1].fit-a[1].fit||b[1].seen-a[1].seen||a[0].localeCompare(b[0]));
console.log(JSON.stringify({counts,summary,rows},null,1));
