function localProbe(bytes,g){
 const N=new Map(g.nodes.map(x=>[x.index,x])),spans=new Map(g.spans.map(x=>[x.node+':'+x.label,x]));
 const at=(n,k)=>{
   if(!n)return undefined;
   const a=spans.get(n.index+':'+n.name+'.'+k);
   if(!a){assert(!n.values[k]);return undefined;}
   assert(a.kind==='p'&&a.start>=n.start&&a.end<=n.end);
   const x=bytes.readInt16BE(a.start),v=x>0?x-1:bytes.readInt16BE(a.start+2)*32767-x-1;
   assert.equal(a.end-a.start,x>0?2:4);assert.equal(v,n.values[k]);
   if(!v)return undefined;
   const y=N.get(v);assert(y);return y;
 };
 const field=(n,k)=>{
   const a=spans.get(n.index+':'+n.name+'.'+k);
   assert(a&&n.start<=a.start&&a.end<=n.end);
   return [a.start,a.end,bytes.subarray(a.start,a.end).toString('hex')];
 };
 const rawBodyAttributes=[];
 for(const a of g.nodes){
   if(a.name!=='ATTRIBUTE'||at(a,'owner')?.name!=='BODY')continue;
   const d=at(a,'definition'),id=at(d,'identifier'),label=id?.values.string;
   if(!['ATOM_ID_2001','BODY_IN_LIGHTWEIGHT_PERM','LAST_BODY_MODIFYING_FEATURE_ID'].includes(label))continue;
   assert.equal(d.name,'ATTRIB_DEF');assert.equal(id.name,'ATT_DEF_ID');
   const vv=a.values.fields.map(i=>N.get(i)).filter(x=>x?.name==='INT_VALUES');
   assert(vv.length===1&&vv[0].values.values.length===1);
   const [p,e,h]=field(vv[0],'values');assert.equal(e-p,4);
   const v=bytes.readInt32BE(p);assert.equal(v,vv[0].values.values[0]);
   rawBodyAttributes.push([a.values.owner,label,p,v]);
 }
 const bodies=g.nodes.filter(n=>n.name==='BODY'),candidate=[];
 for(const B of bodies){
   const rg=at(B,'region'),sh=at(rg,'shell'),face=at(sh,'face'),plane=at(face,'surface');
   if(B.values.body_type!==3||face?.name!=='FACE'||plane?.name!=='PLANE')continue;
   const vertex=at(B,'vertex'),rawFaces=g.nodes.filter(f=>f.name==='FACE'&&(at(f,'shell')===sh||at(f,'front_shell')===sh));
   const rawVertices=g.nodes.filter(x=>x.name==='VERTEX'&&at(x,'owner')===B);
   const allEdges=g.nodes.filter(x=>x.name==='EDGE'&&at(x,'owner')===B);
   const linked=[];let k=at(B,'edge'),last;
   while(k&&k.name==='EDGE'&&at(k,'owner')===B&&at(k,'previous')===last&&!linked.includes(k.index)){
      linked.push(k.index);last=k;k=at(k,'next');
   }
   const sense=n=>{if(!n)return null;const [a,z,v]=field(n,'sense');assert(z-a===1);
     const q=String.fromCharCode(parseInt(v,16));assert.equal(q,n.values.sense);return q;};
   const wholeTopo=rg?.name==='REGION'&&rg.values.type==='V'&&at(rg,'body')===B&&!at(rg,'next')&&!at(rg,'previous')&&
      sh?.name==='SHELL'&&at(sh,'region')===rg&&at(sh,'body')===B&&!at(sh,'next')&&at(sh,'front_face')===face&&at(face,'front_shell')===sh&&
      at(face,'shell')===sh&&!at(face,'next')&&!at(face,'previous')&&!at(face,'next_front')&&!at(face,'previous_front')&&rawFaces.length===1&&!vertex&&!rawVertices.length&&!k&&
      linked.length===allEdges.length&&allEdges.every(n=>linked.includes(n.index));
   const old={body:B.index,face:face.index,faceId:face.values.node_id,plane:plane.index,faces:rawFaces.length,loops:[],
              wholeTopo,ownEdgeCount:linked.length,physicalFaceAndPlaneSense:[sense(face),sense(plane)]};
   candidate.push(old);
   for(let loop=at(face,'loop');loop;loop=at(loop,'next')){
     if(old.loops.some(x=>x.loop===loop.index))break;
     const fin=at(loop,'fin'),edge=at(fin,'edge'),peer=at(fin,'other'),trim=at(fin,'curve');
     const sp=at(trim,'basis_curve'),bc=sp?.name==='SP_CURVE'?at(sp,'b_curve'):undefined,nc=at(bc,'nurbs');
     const row={loop:loop.index,fin:fin?.index??null,edge:edge?.index??null,peer:peer?.index??null,
          trim:trim?.name??null,sp:sp?.name??null,basis:bc?.name??null,nurbs:nc?.name??null,
          physicalSenses:[sense(fin),sense(peer),sense(trim),sense(sp)],rawDepthType:nc?[nc.values.degree,nc.values.n_vertices,nc.values.vertex_dim,nc.values.n_knots,nc.values.periodic,nc.values.rational]:null,
          exactOwnLinks:loop.name==='LOOP'&&at(loop,'face')===face&&fin?.name==='FIN'&&at(fin,'loop')===loop&&
           edge?.name==='EDGE'&&at(edge,'owner')===B&&peer?.name==='FIN'&&at(peer,'other')===fin&&at(peer,'edge')===edge&&
           at(fin,'forward')===fin&&at(fin,'backward')===fin&&at(trim,'owner')===fin&&at(sp,'surface')===plane&&
           at(edge,'fin')===(sense(fin)==='+'?fin:peer),
          noPrimaryCircle:!at(edge,'curve'),literalNoVertices:!at(fin,'vertex')&&!at(peer,'vertex')&&!vertex,
          dummyNoLoop:!at(peer,'loop')&&!at(peer,'forward')&&!at(peer,'backward')&&!at(peer,'curve')&&!at(peer,'next_at_vx')};
     if(nc?.name==='NURBS_CURVE'){
       const k=at(nc,'knots'),m=at(nc,'knot_mult'),v=at(nc,'bspline_vertices');
       assert(k?.name==='KNOT_SET'&&m?.name==='KNOT_MULT'&&v?.name==='BSPLINE_VERTICES');
       row.curve={flags:row.rawDepthType,params:['parm_1','parm_2'].map(k=>field(trim,k)),
          pts:['point_1','point_2'].map(k=>field(trim,k)),plane:['pvec','normal','x_axis'].map(k=>field(plane,k)),
          knots:field(k,'knots'),mult:m.values.mult,controls:field(v,'vertices')};
     }
     old.loops.push(row);
   }
   const ownedFins=g.nodes.filter(n=>n.name==='FIN'&&allEdges.includes(at(n,'edge'))).map(n=>n.index);
   const ownedLoops=g.nodes.filter(n=>n.name==='LOOP'&&at(n,'face')===face).map(n=>n.index);
   const seenFins=old.loops.flatMap(z=>[z.fin,z.peer]);
   old.fullRosters=ownedLoops.length===old.loops.length&&old.loops.every(z=>ownedLoops.includes(z.loop))&&
      ownedFins.length===seenFins.length&&new Set(seenFins).size===seenFins.length&&seenFins.every(i=>ownedFins.includes(i));

 }
 return {rawBodyAttributes,candidate};
}
