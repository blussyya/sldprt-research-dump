'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,root,maps,plan]=process.argv.slice(2).map(x=>p.resolve(x)),codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),G=require(p.join(reader,'src/geom/eval')),
 {build}=require(p.join(reader,'src/brep/native'));
const {dot,sub,dist,norm}=G,tol=1e-9;
const rows=[],W=new Map();
for(const q of JSON.parse(fs.readFileSync(plan)).rows){
 if(q.value<=0)continue;
 if(!W.has(q.file))W.set(q.file,new Map());
 const m=W.get(q.file);
 if(!m.has(q.stream))m.set(q.stream,[]);
 m.get(q.stream).push(q);
}
const hash=b=>createHash('sha256').update(b).digest('hex');
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(p.join(root,f)),d=hash(bytes),Q=W.get(d);
 if(!Q)continue;
 W.delete(d);
 const all=P.streams(bytes,codec),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,d+'.json.gz'))));
 for(const [i,V]of Q){
  const key=map.streams[i].name.replace(/ResolvedFeatures$/,'Partition'),native=all[key];
  const bodies=[];
  if(native)for(const s of P.sections(native,0).out){
   if(s.kind!=='partition')continue;
   const x=XT.parse(s.body,true);
   if(!x.error)bodies.push(build(x));
  }
  for(const q of V){
   const [a,b,c,e]=q.finiteVertices,m=q.value;
   const straight=dist(a,b)===0&&dist(c,e)===0&&Math.abs(dist(a,c)-m)<=tol;
   const anchor=dist(a,c)===0&&norm(a)>1e-9;
   if(!straight&&!anchor)continue;
   const r={file:d,stream:i,at:q.endOfStrings,code:q.code,distanceMetres:m,form:straight?'repeated endpoints':'shared point',heads:bodies.length,
    lines:[],circles:[],shiftedCircleMatches:0,measurementShiftCircleMatches:0};
   rows.push(r);
   for(const [j,B] of bodies.entries()){
    for(const edge of B.edges.values()){
     const s=edge.curve.type==='trimmed'?edge.curve.basis:edge.curve;
     if(straight&&s.type==='line'&&edge.v?.length===2){
      const [x,y]=edge.v.map(v=>B.vertices.get(v)?.p);if(!x||!y)continue;
      const err=Math.min(Math.max(dist(a,x),dist(c,y)),Math.max(dist(a,y),dist(c,x)));
      if(err<=tol)r.lines.push({head:j,edge:edge.id,error:err});
     }
     if(s.type==='circle'){
      const shift=G.add(a,[1e-6,0,0]);
      if(straight&&!edge.v&&Math.abs(2*s.r-m)<=tol){
       const on=q=>Math.max(Math.abs(dot(sub(q,s.c),s.n)),Math.abs(dist(q,s.c)-s.r));
       const err=Math.max(on(a),on(c));
       if(err<=tol)r.circles.push({head:j,edge:edge.id,error:err});
       if(Math.max(on(shift),on(G.add(c,[1e-6,0,0])))<=tol)r.shiftedCircleMatches++;
       const step=G.mul(G.unit(sub(c,a)),1e-6);
       if(Math.max(on(G.add(a,step)),on(G.add(c,step)))<=tol)r.measurementShiftCircleMatches++;
      }
      if(anchor&&(Math.abs(s.r-m)<=tol||Math.abs(2*s.r-m)<=tol)){
       if(dist(s.c,a)<=tol)r.circles.push({head:j,edge:edge.id,error:dist(s.c,a),mode:Math.abs(s.r-m)<=tol?'radius':'diameter',closed:!edge.v});
       if(dist(s.c,shift)<=tol){r.shiftedCircleMatches++;r.measurementShiftCircleMatches++;}
      }
     }
    }
   }
  }
 }
}
console.log(JSON.stringify({unmatchedFiles:W.size,rows},null,1));
