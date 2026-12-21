function boundaryPeer(l,r,b,t){
 const L=N.get(ptr(l,'loop').i),F=N.get(ptr(L,'face').i);
 assert(L.name==='LOOP'&&F.name==='FACE'&&[F.values.shell,F.values.front_shell].some(h=>N.get(h)?.values.body===b.index));
 assert(ptr(l,'other').i===r.index&&ptr(r,'other').i===l.index&&ptr(l,'edge').i===ptr(r,'edge').i);
 assert(new Set([l.values.sense,r.values.sense]).size===2&&[l,r].every(n=>['+','-'].includes(n.values.sense)));
 const roster=new Set();let i=ptr(L,'fin').i;
 while(!roster.has(i)){
   const n=N.get(i),j=ptr(n,'forward').i,bk=N.get(j);
   assert(n.type===17&&ptr(n,'loop').i===L.index&&bk?.type===17&&ptr(bk,'backward').i===i);
   roster.add(i);i=j;
 }
 assert(i===ptr(L,'fin').i&&roster.has(l.index));
 const edge=ptr(r,'edge').i;
 const estate=ptr(N.get(edge),'curve');assert(estate.state==='null');
 const peerFields={};
 for(const k of ['loop','forward','backward','curve']){
   const f=ptr(r,k);
   peerFields[k]=[f.state,f.i??null,f.at??null];
 }
 const id=ptr(r,'loop').i??0;
 if(!id){
   assert(Object.values(peerFields).every(a=>a[0]==='null'&&a[1]===0));
   assert(g.nodes.filter(n=>n.type===17&&n.values.edge===edge).length===2);
   return {loop:null,edge,peer:r.index,activeLoop:L.index,activeFace:F.index,activeCycleSize:roster.size,
           literalPeerNulls:peerFields,signs:[l.values.sense,r.values.sense]};
 }
 const l0=N.get(id),f=N.get(ptr(l0,'face').i),s=N.get(ptr(f,'surface').i);
 assert(l0?.type===15&&f?.type===14&&s&&[f.values.shell,f.values.front_shell].some(h=>N.get(h)?.values.body===b.index));
 const v=[pointFrom(l,b),pointFrom(r,b)];assert(v.every(Boolean));
 const centreKey=['TORUS','SPHERE'].includes(s.name)?'centre':'pvec', axisKey=s.name==='PLANE'?'normal':'axis';
 const params={};
 if(['PLANE','CYLINDER','CONE','TORUS','SPHERE'].includes(s.name)){
   params.origin=field(s,centreKey,3).raw.toString('hex');
   params.axis=field(s,axisKey,3).raw.toString('hex');
   params.reference=field(s,'x_axis',3).raw.toString('hex');
   for(const k of {PLANE:[],CYLINDER:['radius'],CONE:['radius','sin_half_angle','cos_half_angle'],
                   TORUS:['major_radius','minor_radius'],SPHERE:['radius']}[s.name])params[k]=field(s,k,1).raw.toString('hex');
 }
 return {loop:id,edge:ptr(r,'edge').i,peer:r.index,curve:ptr(r,'curve').i??0,
         face:f.index,support:s.index,type:s.name,parameters:params,point:v.map(q=>q.f.raw.toString('hex'))};
}

