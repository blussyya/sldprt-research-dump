'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const G=require(p.join(reader,'src/geom/eval')),{build}=require(p.join(reader,'src/brep/native'));
const tol=1e-9,dist=G.dist,sub=G.sub,add=G.add,mul=G.mul,dot=G.dot,norm=G.norm,cross=G.cross;
const records=JSON.parse(fs.readFileSync(source)),rows=[],availability=[];
const dir=p.join(root,'test files online');
const filename=fs.readdirSync(dir,{recursive:true}).filter(v=>/\.sldprt$/i.test(v)).map(n=>p.join(dir,n))
 .find(fn=>createHash('sha256').update(fs.readFileSync(fn)).digest('hex')===records[0].file);
const raw=fs.readFileSync(filename),sha=createHash('sha256').update(raw).digest('hex'),all=P.streams(raw);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
function attrs(parsed,owner){
 const M=new Map(parsed.nodes.map(n=>[n.index,n])),body=new Set(),faces=new Set(),names=new Map();
 for(const n of M.values()){
  if(n.type!==81)continue;
  const node=M.get(n.values.owner),key=M.get(M.get(n.values.definition)?.values.identifier)?.values.string;
  const v=n.values.fields.flatMap(i=>M.get(i)?.type===82?Array.from(M.get(i).values.values):[]);
  if(key==='LAST_BODY_MODIFYING_FEATURE_ID'&&node?.name==='BODY'&&v[0]===owner)body.add(node.index);
  if(key==='FACE_ID_2001'&&node?.type===14&&v[1]===owner){
   const id=node.values.section_node_id??node.values.node_id;
   faces.add(id);if(!names.has(id))names.set(id,[]);
   names.get(id).push(v.slice(0,8));
  }
 }
 return {body,faces,names};
}
const embed=q=>[q[0],q[1],0];
const reverse=a=>a.slice().reverse();
function geom(M,f){
 return f.loops.map(L=>L.coedges.map(c=>{
  const e=M.edges.get(c.edge),s=e.curve.type==='trimmed'?e.curve.basis:e.curve;
  return {id:e.id,type:s.type,r:s.r,c:s.c,ps:e.v?.map(v=>M.vertices.get(v).p)??null};
 }));
}
const symmetric=(a,b)=>Math.max(...a.map(x=>Math.min(...b.map(y=>dist(x,y)))),
                                ...b.map(y=>Math.min(...a.map(x=>dist(x,y)))));
function check(parsed,r,state){
 const own=attrs(parsed,241);
 if(!own.body.size)return {body:false,caps:0};
 const M=build(parsed);
 const circles=r.groups.flatMap((q,i)=>q.analytic.length===1&&q.analytic[0].kind==='arc'
                              ?[{i,...q.analytic[0]}]:[]);
 const slot=r.groups[r.slotMemberGroup].analytic,A=slot.filter(q=>q.kind==='arc');
 const sv=slot.filter(q=>q.kind==='line').flatMap(q=>q.ends).map(embed);
 const [o,e]=A.map(q=>embed(q.center)),d=G.unit(sub(e,o)),y=[-d[1],d[0],0];
 let caps=0;
 for(const f of M.faces){
  if(f.surface.type!=='plane'||!own.body.has(f.body)||!own.faces.has(f.displayId))continue;
  const L=geom(M,f);
  const full=L.flatMap((l,j)=>l.length===1&&l[0].type==='circle'&&!l[0].ps?[{j,...l[0]}]:[]);
  const holes=L.filter(l=>l.length===4&&l.filter(q=>q.type==='circle').length===2&&l.filter(q=>q.type==='line').length===2);
  if(full.length!==circles.length||holes.length!==1)continue;
  const H=holes[0],arcs=H.filter(q=>q.type==='circle'),tv=H.filter(q=>q.type==='line').flatMap(q=>q.ps);
  const variants=[],neighbors=new Map();
  for(const c of [...full,...H]){
   const ns=M.faces.filter(q=>q.id!==f.id&&q.body===f.body&&q.loops.some(l=>l.coedges.some(e=>e.edge===c.id)));
   neighbors.set(c.id,ns.flatMap(q=>(own.names.get(q.displayId)??[]).map(w=>[q.id,w])));
  }
  for(const order of [arcs,reverse(arcs)])for(const hand of [1,-1]){
   const [U,V]=order,ud=G.unit(sub(V.c,U.c)),vy=mul(cross(f.surface.n,ud),hand);
   const pose=a=>{
    const q=sub(a,o);
    return add(U.c,add(mul(ud,dot(q,d)),mul(vy,dot(q,y))));
   };
   const ends=symmetric(sv.map(pose),tv),rad=Math.max(Math.abs(A[0].radius-U.r),Math.abs(A[1].radius-V.r));
   const shifted=(p,offset)=>add(pose(p),mul(ud,offset));
   const hits=circles.map(q=>{
    const c=embed(q.center),S=full.map(x=>({edge:x.id,err:Math.max(Math.abs(q.radius-x.r),dist(pose(c),x.c)),
                                          shift:Math.max(Math.abs(q.radius-x.r),dist(shifted(c,1e-6),x.c))}));
    const matches=S.filter(x=>x.err<=tol);
        for(const x of matches)x.names=neighbors.get(x.edge);
    return {group:q.i,sourceKeys:q.sourceKeys,matches,wrongShift:S.filter(x=>x.shift<=tol).length};
   });
   const sourceLines=slot.filter(q=>q.kind==='line');
   const sideNames=sourceLines.map(l=>{
    const Q=l.ends.map(a=>pose(embed(a)));
    const hit=H.filter(q=>q.type==='line'&&symmetric(Q,q.ps)<=tol);
    return {sourceKeys:l.sourceKeys,matches:hit.map(q=>({edge:q.id,adjacent:neighbors.get(q.id)}))};
   });
   const arcNames=order.map((q,i)=>({sourceKeys:A[i].sourceKeys,edge:q.id,adjacent:neighbors.get(q.id)}));
   variants.push({hand,slotEdges:order.map(q=>q.id),slotEnds:ends,slotRadius:rad,sideNames,arcNames,
                  circles:hits.filter(q=>q.matches.length===1).length,
                  wrongShift:hits.reduce((n,q)=>n+q.wrongShift,0),hits});
  }
  const good=variants.filter(q=>q.slotEnds<=tol&&q.slotRadius<=tol&&q.circles===circles.length
    &&new Set(q.hits.map(x=>x.matches[0].edge)).size===circles.length);
  rows.push({stream:r.stream,state,face:f.id,body:f.body,slotGroup:r.slotMemberGroup,
             candidates:variants.length,valid:good,alternativeCounts:variants.filter(v=>!good.includes(v)).map(v=>v.circles),
             nameCounts:good.map(v=>v.hits.reduce((a,h)=>{
              for(const k of [0,1])a[k]+=h.matches[0].names.some(([,w])=>w[0]===83&&w[4]===h.sourceKeys[k]);
              return a;
             },[0,0])),
             sideNameCounts:good.map(v=>v.sideNames.reduce((a,h)=>{
              for(const k of [0,1])a[k]+=h.matches.some(q=>q.adjacent.some(([,w])=>w[0]===83&&w[4]===h.sourceKeys[k]));
              return a;
             },[0,0])),
             arcNameCounts:good.map(v=>v.arcNames.reduce((a,h)=>{
              for(const k of [0,1])a[k]+=h.adjacent.some(([,w])=>w[0]===83&&w[4]===h.sourceKeys[k]);
              return a;
             },[0,0]))});
  caps++;
 }
 return {body:true,caps};
}
for(const r of records){
 const key=ix.streams[r.stream].name.replace(/-ResolvedFeatures$/,'-Partition'),S=P.sections(all[key],0).out;
 const C={stream:r.stream,states:0,ownedStates:0,caps:0};
 const read=(model,state)=>{
  C.states++;
  const x=check(model,r,state);
  C.ownedStates+=x.body;C.caps+=x.caps;
 };
 for(const [j,s]of S.entries()){
  if(s.kind!=='partition')continue;
  const b=Buffer.from(s.body),M=XT.parse(b,true);
  if(M.error)throw Error('partition: '+r.stream);
  read(M,j+':final');
  if(S[j+1]?.kind!=='deltas')continue;
  const D=delta(Buffer.from(S[j+1].body),{bytes:b,parsed:M},XT,(g,live)=>read({...M,nodes:[...live.values()]},j+':'+g.id));
  if(D.error)throw Error('delta: '+r.stream);
 }
 availability.push(C);
}
console.log(JSON.stringify({file:sha,availability,rows},null,2));
