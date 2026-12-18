'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps,baseline]=process.argv.slice(2).map(d=>p.resolve(d));
const P=require(p.join(reader,'src/parasolid/partition.js')),xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const W=new Map(JSON.parse(fs.readFileSync(baseline,'utf8')).noFaces.filter(q=>q[2]&&!q[3]).map(q=>[q[0],q[2]]));
const rows=[];
for(const group of ['test files original','test files new','test files online']){
 const d=p.join(root,group);
 for(const f of fs.readdirSync(d,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const filename=p.join(d,f), b=fs.readFileSync(filename), s=createHash('sha256').update(b).digest('hex'), id=s.slice(0,8);
  if(!W.has(id))continue;
  const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,s+'.json.gz'))));
  if(M.sha!==s)throw Error('fixture identity');
  const all=P.streams(b);
  const out=[];
  const neighbors=['model.step','model.stl','model.stp',p.basename(filename).replace(/\.sldprt$/i,'.step'),p.basename(filename).replace(/\.sldprt$/i,'.stl')]
                  .filter(x=>fs.existsSync(p.join(p.dirname(filename),x))).length;
  for(const item of M.streams){
   if(!/^(?:Contents\/)?(?:Config-\d+-)?Partition$/.test(item.name))continue;
   const buf=all[item.name];
   if(!buf)throw Error('missing mapped partition');
   for(const q of P.sections(buf,0).out){
    const X=xt.parse(q.body,true),T=topology(X), F=X.nodes.filter(x=>x.type===14);
    if(X.error||!F.length)continue;
    const G=build(X);
    if(G.faces.length!==F.length)throw Error('face count differs');
    out.push([item.id,F.length,G.edges.size,G.vertices.size,T.checks,T.errors.length,G.bodies.map(b=>b.type).sort()]);
   }
  }
  const total=out.reduce((n,x)=>n+x[1],0);
  if(total!==W.get(id))throw Error('native primary face count');
  rows.push([id,M.version,total,neighbors,out]);
  W.delete(id);
 }
}
if(W.size)throw Error('missing fixture');
console.log(JSON.stringify({rows:rows.sort()},null,2));
