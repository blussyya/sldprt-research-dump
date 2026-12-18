'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(s=>p.resolve(s));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const count={}, rows=[], seen=new Set();
const inc=(k,n=1)=>{count[k]=(count[k]||0)+n;};
for(const folder of ['test files original','test files new','test files online']){
 const d=p.join(root,folder);
 for(const f of fs.readdirSync(d,{recursive:true})){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(d,f)), h=createHash('sha256').update(raw).digest('hex');
  if(seen.has(h))continue;seen.add(h);
  if(!fs.existsSync(p.join(maps,h+'.json.gz')))continue;
  const info=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  inc('map');let A;
  try{A=P.streams(raw);}catch{inc('streamFailure');continue;}
  for(const [name,b] of Object.entries(A)){
   if(!/(?:^|-)Partition$/.test(name))continue;
   inc('partitionStream');
   let Q;try{Q=P.sections(b,0).out;}catch{inc('sectionFailure');continue;}
   for(const [which,q] of Q.entries()){
    if(q.kind!=='partition')continue;
    const X=XT.parse(Buffer.from(q.body),true);
    if(X.error){inc('parseFailure');continue;}
    const N=new Map(X.nodes.map(n=>[n.index,n]));inc('parsed');
    for(const n of X.nodes){
     const v=n.values,surf=n.type===126;
     if(n.type!==136&&!surf)continue;
     inc(surf?'surface':'curve');
     const controls=v.vertex_dim*(surf?v.n_u_vertices*v.n_v_vertices:v.n_vertices);
     const ar=N.get(v.bspline_vertices)?.values?.vertices??[];
     const rest=ar.slice(controls);
     const a=(surf?['u_','v_']:['']).map(s=>{
      const active=v[surf?'n_'+s+'knots':'n_knots'];
      const k=N.get(v[s+'knots'])?.values?.knots??[],m=N.get(v[s+'knot_mult'])?.values?.mult??[];
      const q=k.slice(0,active),u=m.slice(0,active);
      return {active,countK:k.length,countM:m.length,tailK:k.slice(active).map(x=>x===null?'null':x===0?'zero':'nonzero'),
       tailM:m.slice(active),increasing:q.every((v,i)=>!i||q[i-1]<v),sum:u.reduce((a,b)=>a+b,0),
       expected:(surf?v['n_'+s+'vertices']:v.n_vertices)+(surf?v[s+'degree']:v.degree)+1};
     });
     if(ar.length===controls&&a.every(x=>x.countM===x.active&&x.countK===x.active))continue;
     rows.push({file:h,which,code:info.version,node:n.index,surface:surf,
                closed:surf?[v.u_closed,v.v_closed]:v.closed,periodic:surf?[v.u_periodic,v.v_periodic]:v.periodic,
                rational:v.rational,controls,stored:ar.length,restZero:rest.every(x=>x===0),a});
    }
   }
  }
 }
}
console.log(JSON.stringify({count,rows}));
