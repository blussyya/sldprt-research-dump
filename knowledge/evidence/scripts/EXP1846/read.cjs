'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),z=require('node:zlib'),assert=require('node:assert/strict');
const [R,E,D,S,V]=process.argv.slice(2).map(q=>path.resolve(q));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),L=require(E+'/EXP1284/native_selection.cjs').library(R,E);
const ledger=new Map(JSON.parse(fs.readFileSync(V)).frames.map(r=>[[r.h,r.stream,r.frame].join(':'),r]));
const {delta}=require(E+'/EXP659/delta_with_forks.cjs');
const proof=JSON.parse(fs.readFileSync(S)),picks=proof.rows.filter(r=>r[8]==='localOnlyBaseline'&&r[5]===r[6]&&r.at(-1)==='member1');
assert(picks.length===183);
const wanted=new Map();
for(const r of picks.filter(r=>r[0].startsWith('3c4752f1'))){const a=wanted.get(r[0])??[];a.push(r);wanted.set(r[0],a);}
const G=Buffer.from(P.GUID),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync}, out=[];
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
function local(data){
  const out=[];
  for(let p=data.indexOf(G);p>=4;p=data.indexOf(G,p+1)){
    const end=p+data.readUInt32LE(p-4);
    if(end>data.length)continue;
    const s=P.sections(data.subarray(0,end),p-4,codec);
    if(!s.error&&s.out.length===1&&['plain','partition'].includes(s.out[0].kind))out.push(s.out[0]);
  }
  return out;
}
function frame(s,index,source){
  const bytes=Buffer.from(s.body), digest=sha(bytes),g=X.parse(bytes,true);
  if(g.error||!g.terminated||g.total!==g.consumed)return {index,source,digest,refusal:true,at:s.start};
  return {index,source,digest,at:s.start,g,bodies:L.bodies(g)};
}
for(const f of fs.readdirSync(D,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(D,f)),h=sha(raw),cases=wanted.get(h);
 if(!cases)continue;wanted.delete(h);
 const A=L.archive(raw),cfg=cases[0][5];
 assert(cases.every(r=>r[5]===cfg&&r[4]===A.code));
 const locals=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n));
 const ordinary=A.names.filter(n=>new RegExp('^(?:Contents/)?(?:Config-'+cfg+'-)?Partition$','i').test(n)&&(!/\/Partition$/i.test(n)||cfg===0||n.includes('Config-'+cfg+'-')));
 assert.equal(locals.length,1);assert(ordinary.length<=1);
 const lb=A.read(locals[0]),parts=ordinary.length?P.sections(A.read(ordinary[0]),0,codec):{out:[],error:null};
 const frames=[...local(lb).map((s,j)=>frame(s,j,'local')),...parts.out.flatMap((s,j)=>s.kind==='partition'?[frame(s,j,'primary')]:[])];
 const physical=new Map();
 for(const r of cases){const k=r[3]+':'+r[13];const a=physical.get(k)??[];a.push(r);physical.set(k,a);}
 const groups=[];
 for(const ls of physical.values()){
   const [r]=ls;
   const previous=ledger.get([h,r[1],r[2]].join(':'));
   assert(previous?.expandedDigest===r[3]&&previous.streamDigest===sha(lb));
   const exact=frames.filter(q=>q.digest===r[3]&&q.source==='local'&&q.at===previous.offsets[0]);
   assert.equal(exact.length,1);const [f]=exact;
   assert(!f.refusal);
   const b=f.bodies.find(b=>b.ptr===r[13]);
   assert(b?.member===1);
   const N=new Map(f.g.nodes.map(n=>[n.index,n]));
   function root(face){
     const ids=new Set();
     for(const k of ['shell','front_shell']){
       const sh=N.get(face.values[k]);
       if(sh?.type!==13)return null;
       if(sh.values.body)ids.add(sh.values.body);
       if(sh.values.region){const q=N.get(sh.values.region);if(q?.type!==19||!q.values.body)return null;ids.add(q.values.body);}
     }
     return ids.size===1?[...ids][0]:null;
   }
   const ownedFaces=f.g.nodes.filter(q=>q.type===14&&root(q)===b.ptr), faceSet=new Set(ownedFaces.map(x=>x.index));
   const loops=f.g.nodes.filter(q=>q.type===15&&faceSet.has(q.values.face)),loopSet=new Set(loops.map(q=>q.index));
   const fins=f.g.nodes.filter(q=>q.type===17&&loopSet.has(q.values.loop)),finSet=new Set(fins.map(q=>q.index));
   const edges=f.g.nodes.filter(q=>q.type===16&&q.values.owner===b.ptr),edgeSet=new Set(edges.map(q=>q.index));
   const trims=f.g.nodes.filter(q=>q.type===133&&(finSet.has(q.values.owner)||edgeSet.has(q.values.owner)));
   const directTrims=trims.filter(q=>N.get(q.values.owner)?.values.curve===q.index);
   const matches=b.atom===null?[]:frames.flatMap(q=>(q.bodies??[]).filter(n=>n.atom===b.atom).map(n=>[q.source,q.index,q.digest,n.ptr,n.member,n.modifier,n.faces]));
   const faceIds=ownedFaces.map(q=>q.values.node_id);
   assert(ls.every(x=>faceSet.has(x[12])));
   const B=N.get(b.ptr);
   const vertices=f.g.nodes.filter(n=>n.type===18&&n.values.owner===B.index);
   const vertSet=new Set(vertices.map(n=>n.index));
   const regions=f.g.nodes.filter(n=>n.type===19&&n.values.body===B.index);
   const regSet=new Set(regions.map(n=>n.index));
   const shells=f.g.nodes.filter(n=>n.type===13&&(n.values.body===B.index||regSet.has(n.values.region)));
   const shellSet=new Set(shells.map(n=>n.index));
   const failures={};
   const bad=(stage,id)=>{const q=failures[stage]??={count:0,first:id};q.count++;};
   function walk(head,type,next,expected,prev=null){
     const seen=new Set();let id=head,last=0,why=null;
     if(!Number.isInteger(id))return [0,'absentHead'];
     while(id){
       const n=N.get(id);
       if(n?.type!==type||!expected.has(id)||seen.has(id)){why='wrongOrRepeat';break;}
       if(prev&&n.values[prev]!==last){why='badBacklink';break;}
       seen.add(id);last=id;id=n.values[next];
       if(!Number.isInteger(id)){why='absentNext';break;}
     }
     if(!why&&seen.size!==expected.size)why='incompleteRoster';
     return [seen.size,why];
   }
   const rosters={
     bodyRegions:walk(B.values.region,19,'next',regSet,'previous'),
     bodyShells:walk(B.values.shell,13,'next',shellSet),
     bodyEdges:walk(B.values.edge,16,'next',edgeSet,'previous'),
     bodyVertices:walk(B.values.vertex,18,'next',vertSet,'previous')
   };
   const regionShells=[];
   for(const rg of regions){
     const own=new Set(shells.filter(q=>q.values.region===rg.index).map(q=>q.index));
     regionShells.push([rg.index,own.size,walk(rg.values.shell,13,'next',own)]);
   }
   const faceRosters=[];
   for(const sh of shells){
     const K=[];
     for(const [head,owner,next,prev] of [['face','shell','next','previous'],['front_face','front_shell','next_front','previous_front']]){
       const expect=new Set(ownedFaces.filter(q=>q.values[owner]===sh.index).map(q=>q.index));
       K.push([head,expect.size,walk(sh.values[head],14,next,expect,prev)]);
     }
     faceRosters.push([sh.index,K]);
   }
   const loopsSeen=new Set(),finsSeen=new Set(),finUsage=new Map();
   const roles={};
   const count=k=>roles[k]=(roles[k]??0)+1;
   for(const face of ownedFaces){
     let id=face.values.loop;let local=0;
     while(id){
       const l=N.get(id);
       if(l?.type!==15||l.values.face!==face.index||loopsSeen.has(id)){bad('faceLoopChain',face.index);break;}
       loopsSeen.add(id);local++;
       let s=l.values.fin, start=s; const ring=new Set();
       if(!s)bad('emptyOrAbsentLoopFin',l.index);
       while(s&&!ring.has(s)){
         const q=N.get(s),fwd=N.get(q?.values.forward);
         if(q?.type!==17||q.values.loop!==id||fwd?.type!==17||fwd.values.backward!==s||finsSeen.has(s)){
           bad('reciprocalLoopFin',s);break;
         }
         finsSeen.add(s);ring.add(s);
         const e=N.get(q.values.edge),peer=N.get(q.values.other);
         if(e?.type!==16||!edgeSet.has(e.index)||peer?.type!==17||peer.index===s||peer.values.edge!==e.index||
              peer.values.other!==s||![s,peer.index].includes(e.values.fin)){bad('edgePeer',s);}
         else{
           const qv=q.values.vertex,pv=peer.values.vertex;
           if(!((vertSet.has(qv)&&vertSet.has(pv))||(qv===0&&pv===0)))bad('ownedOrLiteralNullVertices',s);
           const nextPeer=N.get(fwd.values.other);
           if(qv!==nextPeer?.values.vertex)bad('vertexOrder',s);
           const a=finUsage.get(e.index)??new Set();a.add(s);finUsage.set(e.index,a);
         }
         s=q.values.forward;
       }
       if(s!==start)bad('unclosedLoop',l.index);
       count('loopLength'+ring.size);
       id=l.values.next;
     }
     if(!local)bad('faceWithoutLoop',face.index);
     count('faceLoopCount'+local);
   }
   for(const q of loops)if(!loopsSeen.has(q.index))bad('unvisitedLoop',q.index);
   for(const q of fins)if(!finsSeen.has(q.index))bad('unvisitedAttachedFin',q.index);
   for(const e of edges){
     const q=N.get(e.values.fin),p=N.get(q?.values.other),n=finUsage.get(e.index)?.size??0;
     if(q?.type!==17||p?.type!==17||q.index===p.index||q.values.edge!==e.index||p.values.edge!==e.index||
        p.values.other!==q.index){bad('edgeWithoutReciprocalPair',e.index);continue;}
     if(n===2){count('twoAttachedFINs');continue;}
     if(n===1){
       const open=finUsage.get(e.index).has(q.index)?p:q;
       if(['loop','forward','backward','curve'].every(k=>open.values[k]===0)){count('literalOpenPeer');continue;}
     }
     bad('edgeUseCountOrOpenPeer',e.index);
   }
   for(const v of vertices){
     const p=N.get(v.values.point),fin=N.get(v.values.fin);
     if(p?.type!==29||p.values.owner!==v.index)bad('pointBacklink',v.index);
     if(fin?.type!==17||fin.values.vertex!==v.index)bad('vertexFinHead',v.index);
   }
   const cornerByVertex=new Map(),finsByVertex=new Map();
   for(const q of f.g.nodes)if(q.type===17&&vertSet.has(q.values.vertex)){
     const fan=finsByVertex.get(q.values.vertex)??new Set();fan.add(q.index);finsByVertex.set(q.values.vertex,fan);
     if(!finsSeen.has(q.index))continue;
     const y=N.get(q.values.forward),a=q.values.edge,c=y?.values.edge;
     const corners=cornerByVertex.get(q.values.vertex)??[];corners.push([a,c]);cornerByVertex.set(q.values.vertex,corners);
   }
   const vertexLinks={};
   const tally=k=>vertexLinks[k]=(vertexLinks[k]??0)+1;
   for(const v of vertices){
     const adj=new Map(),fan=finsByVertex.get(v.index)??new Set();
     let id=v.values.fin;const visited=new Set();
     while(id&&!visited.has(id)&&fan.has(id)){visited.add(id);id=N.get(id).values.next_at_vx;}
     if(visited.size===fan.size&&fan.size&&id===0)tally('savedFINHeadLinear');
     else if(visited.size===fan.size&&fan.size&&id===v.values.fin)tally('savedFINHeadCycle');
     else bad('vertexFINGraph',v.index);
     for(const q of fan){const e=N.get(q).values.edge;if(edgeSet.has(e))adj.set(e,[]);}
     for(const [a,c] of cornerByVertex.get(v.index)??[]){
       if(!adj.has(a)||!adj.has(c)){bad('vertexCornerUnownedEdge',v.index);continue;}
       adj.get(a).push(c);adj.get(c).push(a);
     }
     if(!adj.size){bad('emptyVertexLink',v.index);continue;}
     const stack=[[...adj.keys()][0]], seen=new Set();
     while(stack.length){const x=stack.pop();if(seen.has(x))continue;seen.add(x);stack.push(...adj.get(x));}
     const degrees=[...adj.values()].map(q=>q.length),one=degrees.filter(n=>n===1).length;
     if(seen.size!==adj.size||degrees.some(n=>n===0||n>2)||![0,2].includes(one))bad('nonmanifoldVertexLink',v.index);
     else tally(one?'boundaryPath':'interiorCycle');
   }
   const top={rosters,faceRosters,regionShells,vertexLinks,failures,roles,typedBodyType:B.values.body_type,
      regions:regions.length,shells:shells.length,edges:edges.length,vertices:vertices.length};
   const spans=new Map(f.g.spans.map(s=>[s.node+':'+s.label,s]));
   const rawFrame=local(lb)[f.index].body,xraw=Buffer.from(rawFrame);
   assert.equal(sha(xraw),f.digest);
   function words(n,k){
     const s=spans.get(n.index+':'+n.name+'.'+k);
     if(!s||s.start<n.start||s.end>n.end||![8,24].includes(s.end-s.start))return null;
     const x=xraw.subarray(s.start,s.end);
     for(let j=0;j<x.length;j+=8)if(!Number.isFinite(x.readDoubleBE(j))||x.readBigUInt64BE(j)===0xc2bc928f996e0000n)return null;
     return x.toString('hex');
   }
   function carrier(n){
     if(!n)return null;
     const fields={LINE:['pvec','direction'],CIRCLE:['centre','normal','x_axis','radius'],PLANE:['pvec','normal'],
       CYLINDER:['pvec','axis','x_axis','radius'],CONE:['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle'],
       TORUS:['centre','axis','x_axis','major_radius','minor_radius'],TRIMMED_CURVE:['point_1','point_2','parm_1','parm_2']};
     return [n.index,n.name,Object.fromEntries((fields[n.name]??[]).map(k=>[k,words(n,k)])),
       n.type===133?carrier(N.get(n.values.basis_curve)):null];
   }
   const points=Object.fromEntries(vertices.map(v=>[v.index,words(N.get(v.values.point),'pvec')]));
   const edgeRoot=spans.get(B.index+':BODY.edge');
   const oldIds=[618,602];
   const oldBound=oldIds.map(id=>[id,...['parm_1','parm_2'].map(k=>spans.get(id+':TRIMMED_CURVE.'+k).start)]);
   const gdata={points,identity:[[edgeRoot.start,edgeRoot.end,B.values.edge],oldBound],
      edges:edges.map(e=>{
        const q=N.get(e.values.fin),p=N.get(q.values.other),other=q.values.sense==='+'?p:q,forward=other===q?p:q;
        return [e.index,[other.values.vertex,forward.values.vertex],carrier(N.get(e.values.curve)),
          [q,p].map(k=>[k.index,k.values.vertex,N.get(N.get(k.values.loop)?.values.face)?.index??0,carrier(N.get(k.values.curve))])];
      }),
      faces:ownedFaces.map(q=>[q.index,carrier(N.get(q.values.surface)),
        [...new Set(fins.filter(k=>N.get(k.values.loop)?.values.face===q.index).map(k=>k.values.vertex))]])};
   groups.push({gdata,top,stream:r[1],frame:r[2],digest:r[3],body:b.ptr,atom:b.atom,modifier:b.modifier,gridCount:ls.length,
      faces:ownedFaces.length,loops:loops.length,fins:fins.length,trims:trims.length,directTrims:directTrims.length,
      uniqueFaceIds:new Set(faceIds).size,matches});
 }
 const atoms=new Set(groups.map(x=>x.atom)), history=[];
 for(let j=0;j<parts.out.length-1;j++){
   if(parts.out[j].kind!=='partition'||parts.out[j+1].kind!=='deltas')continue;
   const bytes=Buffer.from(parts.out[j].body),parsed=X.parse(bytes,true),hits=[];
   assert(parsed.terminated&&!parsed.error&&parsed.total===parsed.consumed);
   let n=0,forked=0;
   const r=delta(Buffer.from(parts.out[j+1].body),{bytes,parsed},X,(g,live)=>{
     n++;if(g.header[4]!==0)forked++;
     const matches=L.bodies({nodes:[...live.values()]}).filter(b=>atoms.has(b.atom));
     if(matches.length)hits.push([g.id,g.header[4]!==0,matches.map(b=>[b.ptr,b.atom,b.member,b.modifier,b.faces])]);
   });
   const guarded=!r.error&&!Object.keys(r.mismatch??{}).length;
   history.push([j,guarded,n,forked,guarded?hits:[]]);
 }
 out.push({h,cfg,history,save:A.code,localStreamDigest:sha(lb),ordinaryKinds:parts.out.map(q=>q.kind),ordinaryError:!!parts.error,
  frames:frames.map(q=>[q.source,q.index,q.at,q.digest,!!q.refusal,q.bodies?.length??0]),groups});
}
assert.equal(wanted.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
