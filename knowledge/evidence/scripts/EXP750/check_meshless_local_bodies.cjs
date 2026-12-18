'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps,nonDisplay,manifest,proof]=process.argv.slice(2).map(d=>p.resolve(d));
const P=require(p.join(reader,'src/parasolid/partition.js')),xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const want=new Map(),counts={},out=[];
const N=new Set(JSON.parse(fs.readFileSync(nonDisplay,'utf8')).noFaces.map(x=>x[0]));
const matched=new Set(JSON.parse(fs.readFileSync(proof,'utf8')).rows.map(q=>[q[0],q[5],q[6]].join(':')));
for(const r of JSON.parse(fs.readFileSync(manifest,'utf8'))){
 if(!N.has(r[0]))continue;
 const a=want.get(r[0])??[];a.push(r);want.set(r[0],a);
}
const add=(k,n=1)=>counts[k]=(counts[k]??0)+n;
for(const folder of ['test files original','test files new','test files online']){
 const d=p.join(root,folder);
 for(const f of fs.readdirSync(d,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const src=p.join(d,f),bytes=fs.readFileSync(src),full=createHash('sha256').update(bytes).digest('hex'),id=full.slice(0,8);
  if(!want.has(id))continue;
  const index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,full+'.json.gz'))));
  if(index.sha!==full)throw Error('fixture identity differs');
  const all=P.streams(bytes);
  add('filesWithLocalSections');
  const nearby=['model.step','model.stp','model.stl',p.basename(src).replace(/\.sldprt$/i,'.step'),p.basename(src).replace(/\.sldprt$/i,'.stl')];
  add('filesWithAdjacentExport',Number(nearby.some(x=>fs.existsSync(p.join(p.dirname(src),x)))));
  for(const [dig,stream,entry,slot,start,flag,ptr,def,att,field,value,faceCount] of want.get(id)){
   const n=index.streams[stream];
   if(!n.name.endsWith('LocalBodies'))throw Error('expected LocalBodies stream');
   const b=Buffer.from(all[n.name]), end=start+4+b.readUInt32LE(start);
   const arm=P.sections(b.subarray(0,end),start).out;
   if(arm.length!==1)throw Error('native section boundary');
   const X=xt.parse(arm[0].body,true), T=topology(X), native=X.nodes.filter(x=>x.type===12);
   if(X.error||native.length!==1||native[0].index!==ptr)throw Error('section ownership');
   const check=X.nodes.filter(n=>n.type===14).length;
   if(check!==faceCount)throw Error('saved face count');
   const selected=matched.has([id,stream,start].join(':'));
   add('savedSections'); add('savedFaces',check); add('topologyChecks',T.checks);
   add('sectionsWithGuidJoins',Number(selected));
   add('topologyClean',Number(T.errors.length===0));
   add('topologyCleanWithGuidJoin',Number(selected&&T.errors.length===0));
   let G=null, err=null;
   try{G=build(X);}catch(e){err=e.message;}
   const o=[id,stream,entry,slot,start,end,ptr,check,selected,T.checks,T.errors.length];
   if(!G){add('buildStops');if(selected)add('guidBuildStops');out.push([...o,null,err]);continue;}
   if(G.bodies.length!==1||G.faces.length!==faceCount)throw Error('incomplete native build');
   const [body]=G.bodies;
   add('builtSections');add('builtFaces',G.faces.length);
   add('built'+body.type);
   add('builtSectionsWithGuidJoin',Number(selected));
   add('builtFacesWithGuidJoin',selected?G.faces.length:0);
   for(const f of G.faces){
    if(!f.surface?.type)throw Error('face without surface type');
    add('surface.'+f.surface.type);
   }
   out.push([...o,body.type,G.faces.length,G.edges.size,G.vertices.size]);
  }
  want.delete(id);
 }
}
if(want.size)throw Error('missing fixture');
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
