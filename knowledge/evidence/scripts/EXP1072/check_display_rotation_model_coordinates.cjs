'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const [reader,root,maps,report]=process.argv.slice(2).map(n=>p.resolve(n));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),G=require(reader+'/src/geom/eval');
const {add,sub,dot,mul,norm,cross,surfaceDistance}=G;
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const Z=JSON.parse(fs.readFileSync(report)),W=new Map(),R=[];
for(const [h,i,c,q,a,typeAt,owner,category,name,lit,matched,shifted,width,rot]of Z.rows){
 if(!matched||!rot||category!=='Extrusion')continue;
 if(!W.has(h))W.set(h,[]);
 W.get(h).push({i,c,q,a,typeAt,owner,category,name,lit,width});
}
function apply(M,p){
 return [dot(p,M.slice(0,3)),dot(p,M.slice(3,6)),dot(p,M.slice(6,9))];
}
const transpose=M=>[M[0],M[3],M[6],M[1],M[4],M[7],M[2],M[5],M[8]];
function stages(b,call){
 const blocks=P.sections(b,0,codec).out;
 for(const [i,s]of blocks.entries()){
  if(s.kind!=='partition')continue;
  const bytes=Buffer.from(s.body),x=X.parse(bytes,true);
  if(x.error)continue;
  call(x,[i,'head']);
  if(blocks[i+1]?.kind==='deltas')delta(Buffer.from(blocks[i+1].body),{bytes,parsed:x},X,(g,L)=>
   call({...x,nodes:[...L.values()]},[i,g.id]));
 }
}
for(const n of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(p.join(root,n)),file=createHash('sha256').update(bytes).digest('hex'),Q=W.get(file);
 if(!Q)continue;
 W.delete(file);
 const S=P.streams(bytes,codec),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz')))),I=new Map();
 for(const q of Q){
  const raw=map.streams[q.i].name,key=raw.replace(/ResolvedFeatures$/,'Partition'),b=Buffer.from(S[raw]);
  const vec=(a,n=3)=>Array.from({length:n},(_,i)=>b.readDoubleLE(q.q+a+8*i));
  const M=vec(-129,9),P=[vec(56),vec(104)],axis=vec(194),trans=vec(-57),length=b.readDoubleLE(q.typeAt);
  if(b.readDoubleLE(q.q-33)!==1)throw Error('unit scale was required');
  const span=R.push({file,stream:q.i,code:q.c,q:q.q,owner:q.owner,params:q.name,length,states:0,
                    ownedPairs:0,projectionDirection:{},forms:{},shiftedWorldPair:0})-1;
  if(!I.has(key))I.set(key,[]);
  I.get(key).push({q,M,P,axis,trans,length,out:R[span]});
 }
 for(const [key,records]of I){
  if(!S[key])continue;
  stages(S[key],(x,stage)=>{
   const N=new Map(x.nodes.map(n=>[n.index,n])),labels=new Map();
   let m;
   try{m=build(x);}catch(e){return;}
   for(const n of x.nodes){
    if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
    const d=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
    const f=N.get(n.values.owner);if(f?.type===14)labels.set(f.values.node_id,d);
   }
   const planes=m.faces.filter(f=>f.surface.type==='plane');
   for(const {q,M,P,axis,trans,length,out}of records){
    out.states++;
    const far=planes.filter(f=>labels.get(f.id)?.[0]===40&&labels.get(f.id)?.[1]===q.owner);
    if(!far.length)continue;
    const pair=[];
    for(const f of far)for(const g of planes){
     if(f===g||f.body!==g.body||norm(cross(f.surface.n,g.surface.n))>1e-11)continue;
     const d=Math.abs(dot(f.surface.n,sub(f.surface.p,g.surface.p)));
     if(Math.abs(d-length)<=1e-9)pair.push([f,g]);
    }
    if(!pair.length)continue;
    out.ownedPairs+=pair.length;
    for(const [form,rot]of [['forward',M],['transpose',transpose(M)],['control',[1,0,0,0,1,0,0,0,1]]]){
     for(const [f,g]of pair){
      const n=f.surface.n;
      if(norm(cross(apply(rot,axis),n))>1e-11)continue;
      out.projectionDirection[form]=(out.projectionDirection[form]??0)+1;
      for(const [t,shift]of [['none',[0,0,0]],['after',trans],['before',apply(rot,trans)],
                             ['negativeAfter',mul(trans,-1)],['negativeBefore',mul(apply(rot,trans),-1)]]){
       const a=P.map(p=>add(apply(rot,p),shift));
       function fits(points){
        const D=(i,j)=>Math.max(Math.abs(surfaceDistance(f.surface,points[i]).d),Math.abs(surfaceDistance(g.surface,points[j]).d));
        return Math.min(D(0,1),D(1,0))<=1e-9;
       }
       if(fits(a))out.forms[form+'.'+t]=(out.forms[form+'.'+t]??0)+1;
       if(form==='forward'&&t==='negativeBefore'&&fits(a.map(p=>add(p,mul(f.surface.n,1e-6)))))out.shiftedWorldPair++;
      }
     }
    }
   }
  });
 }
}
if(W.size)throw Error('missing files');
console.log(JSON.stringify(R.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.q-b.q),null,1));
