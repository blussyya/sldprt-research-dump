'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,supports,points,native]=process.argv.slice(2).map(v=>p.resolve(v));
const {streams}=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const H=new Map(),N=new Map(),W=new Map(),C={},Q=[],seen=new Set();
const hash=b=>createHash('sha256').update(b).digest('hex');
const read=f=>JSON.parse(fs.readFileSync(f,'utf8'));
const inc=(k,n=1)=>{C[k]=(C[k]??0)+n;};
const near=(a,b,u=1e-9)=>Math.hypot(...a.map((x,i)=>x-b[i]))<=u;
for(const r of read(supports))H.set(r[0]+':'+r[1]+':'+r[5],r);
for(const r of read(native).rows)N.set(r[0]+':'+r[1]+':'+r[5],r);
for(const row of read(points).rows){
 const d=row[0];
 if(!W.has(d))W.set(d,[]);
 W.get(d).push(row);
}
for(const sub of ['test files new','test files original','test files online']){
 const dir=p.join(root,sub);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,rel)),d=hash(raw);
  if(!W.has(d)||seen.has(d))continue;
  seen.add(d);
  const ss=streams(raw),cache=new Map();
  for(const [_,i,c,name,a,end,at,slot,x,xy,key,[plane]] of W.get(d)){
   const [pd,pEnd,O,normal,R,v]=plane;
   const scope=H.get(d+':'+i+':'+pd);
   if(!scope)continue;
   const wanted=N.get(d.slice(0,8)+':'+i+':'+at);
   if(!wanted)continue;
   const matched=wanted[15].filter(x=>x[6]);
   inc('withNativeCheck');
   inc('withExactLoop',!!matched.length);
   if(!cache.has(i+':'+pd)){
    const raw=Buffer.from(ss[name]),[frame]=scope[14];
    const b=Buffer.concat(frame.chunks.map(([a,z0])=>z.inflateSync(raw.subarray(a+8,z0))));
    if(hash(b)!==frame.digest)throw Error('different embedded partition');
    const parsed=xt.parse(b,true);
    if(parsed.error||topology(parsed).errors.length)throw Error('bad embedded graph');
    const N=new Map(parsed.nodes.map(k=>[k.index,k])),out=new Set();
    for(const f of parsed.nodes.filter(k=>k.type===14)){
     const L=new Set();
     for(let l=f.values.loop;l;l=N.get(l).values.next){
      if(L.has(l))throw Error('cyclic loop list');L.add(l);
      const head=N.get(l).values.fin;
      if(!head)continue;
      let u=head;const F=new Set();
      do{
       if(F.has(u))throw Error('bad ring');F.add(u);
       const n=N.get(u).values;
       if(n.vertex)out.add(n.vertex);
       u=n.forward;
      }while(u!==head);
     }
    }
    const verts=[...out].map(id=>{
     const n=N.get(id);
     return [id,n.values.node_id,N.get(n.values.point).values.pvec];
    });
    cache.set(i+':'+pd,verts);
   }
   const wantedPoint=O.map((v,j)=>v+R[j*3]*xy[0]+R[j*3+1]*xy[1]);
   const V=cache.get(i+':'+pd),E=V.filter(x=>near(x[2],wantedPoint));
   const ctl=V.filter(x=>near(x[2],wantedPoint.map((y,j)=>y+R[j*3]*1e-6)));
   inc('oneEmbeddedVertexAtPoint',E.length===1);
   inc('shiftedControl',!!ctl.length);
   if(E.length!==1)continue;
   const [emIndex,emID]=E[0];
   inc('embeddedIndexAgrees',matched.some(v=>v[4]===emIndex));
   inc('embeddedNodeIDAgrees',matched.some(v=>emID!==0&&v[5]===emID));
   inc('embeddedOneOffsetNodeIDAgrees',matched.some(v=>emID!==0&&v[5]===emID+1));
   const ids=new Set(matched.map(x=>x[5]));
   if(ids.size>1){
    inc('ambiguousNativeNodeID');
    inc('embeddedIDSelectsOne',ids.has(emID));
    Q.push([d.slice(0,8),i,c,at,pd,emIndex,emID,matched]);
   }
  }
 }
}
console.log(JSON.stringify({counts:C,ambiguous:Q.sort()},null,2));
