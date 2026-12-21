function whole(x,g,N,body,M,F,E,V,faces,top){
 const sp=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 function ptr(n,k){
  const s=sp.get(n.index+':'+n.name+'.'+k);assert(s?.kind==='p');
  const a=x.readInt16BE(s.start),v=a>0?a-1:x.readInt16BE(s.start+2)*32767-a-1;
  assert(a!==0&&s.end-s.start===(a>0?2:4)&&v===n.values[k]);return v;
 }
 function raw(n,k,width=3){
  const s=sp.get(n.index+':'+n.name+'.'+k),vs=[n.values[k]].flat();
  assert(vs.length===width&&s.end-s.start===8*width&&s.start>=n.start&&s.end<=n.end);
  return vs.map((v,i)=>{assert(Number.isFinite(v)&&Object.is(x.readDoubleBE(s.start+8*i),v));return exact(v);});
 }
 const sq=a=>dot(a,a),zero=a=>!a.some(Boolean),add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,s)=>a.map(x=>x*BigInt(s));
 const equal=(a,b)=>zero(subtract(a,b)),same=(a,b)=>a.length===b.length&&new Set(a).size===a.length&&new Set(b).size===b.length&&a.every(k=>b.includes(k));
 const get=(n,k)=>N.get(ptr(n,k));
 function savedSense(n){
  const a=sp.get(n.index+':'+n.name+'.sense');
  assert(a?.kind==='c'&&a.end===a.start+1&&a.start>=n.start&&a.end<=n.end);
  const c=String.fromCharCode(x[a.start]);
  assert(c===n.values.sense);
  return sense(c);
 }
 const units=exact(1)**2n;
 const S=f=>get(N.get(f.face),'surface');
 const O=f=>raw(S(f),'pvec');
 const signOfFace=f=>savedSense(N.get(f.face))*savedSense(S(f));
 const normal=f=>mul(raw(S(f),'normal'),signOfFace(f));
 function point(i){
  const v=N.get(i),p=get(v,'point');
  assert(v.type===18&&ptr(v,'owner')===body.ptr&&p.type===29&&ptr(p,'owner')===i);
  return raw(p,'pvec');
 }
 function ref(k){
  const f=N.get(k.fin),e=get(f,'edge'),q=get(f,'other'),c=get(e,'curve'),a=ptr(q,'vertex'),b=ptr(f,'vertex');
  assert(c.name===k.curveType&&c.index===k.curve&&c.values.owner===e.index&&ptr(c,'owner')===e.index&&ptr(e,'owner')===body.ptr);
  assert(q.type===17&&ptr(q,'other')===f.index&&ptr(q,'edge')===e.index&&ptr(f,'curve')===0&&ptr(q,'curve')===0);
  assert(savedSense(f)===-savedSense(q)&&[f.index,q.index].includes(ptr(e,'fin')));
  assert(a===0&&b===0||a!==b&&a>0&&b>0);
  return {e:e.index,f:f.index,q:q.index,a,b,A:a?point(a):null,B:b?point(b):null,c,sg:savedSense(f)*savedSense(c)};
 }
 function line(j){
  const o=raw(j.c,'pvec'),d=raw(j.c,'direction');
  assert(j.c.name==='LINE'&&j.A&&j.B&&!zero(d)&&zero(cross(subtract(j.A,o),d))&&zero(cross(subtract(j.B,o),d)));
  assert(sign(dot(subtract(j.B,j.A),d))===j.sg);
  return j;
 }
 function circle(j,ax,R,base){
  const C=raw(j.c,'centre'),n=raw(j.c,'normal'),x=raw(j.c,'x_axis'),[r]=raw(j.c,'radius',1);
  assert(j.c.name==='CIRCLE'&&sq(n)===units&&sq(x)===units&&dot(n,x)===0n&&r===R&&r>0n);
  assert(zero(cross(n,ax))&&zero(cross(subtract(C,base),ax)));
  const radial=j.A?subtract(j.A,C):null;
  if(radial)assert(sq(radial)===r*r&&dot(radial,n)===0n&&equal(subtract(j.B,C),mul(radial,-1)));
  return {...j,C,n,radial};
 }
 function framed(f){
  const F0=N.get(f.face),surface=S(f);assert(F0.type===14&&surface.index===ptr(F0,'surface'));
  assert(ptr(surface,'owner')===F0.index);
  const plans=f.loops.map(l=>l.map(ref));
  let l=get(F0,'loop');const seen=new Set();
  for(const p of plans){
   assert(l.type===15&&ptr(l,'face')===F0.index&&!seen.has(l.index)&&ptr(l,'fin')===p[0].f);
   seen.add(l.index);
   for(let i=0;i<p.length;i++){
    const a=p[i],b=p[(i+1)%p.length],fa=N.get(a.f),fb=N.get(b.f);
    assert(ptr(fa,'loop')===l.index&&a.b===b.a&&ptr(fa,'forward')===b.f&&ptr(fb,'backward')===a.f);
   }
   l=get(l,'next');
  }
  assert(!l&&g.nodes.filter(n=>n.type===15&&ptr(n,'face')===F0.index).length===plans.length);
  return plans;
 }
 assert(faces.length===10&&top.vertexLinks.interiorCycle===16&&top.regions===2&&top.shells===2&&!Object.keys(top.failures).length);
 assert(top.regionShells.length===2&&top.regionShells.every(row=>row[2][0]===1&&row[2][1]===null));
 const caps=faces.filter(f=>f.surface==='plane'&&f.loops.length===2);
 const planes=faces.filter(f=>f.surface==='plane'&&f.loops.length===1);
 const cylinders=faces.filter(f=>f.surface==='cylinder'&&f.loops.length===1);
 assert(caps.length===2&&planes.length===4&&cylinders.length===4);
 let bodyAxis=null;
 const wallByEdge=new Map(cylinders.flatMap(f=>framed(f).flat().filter(j=>j.c.name==='CIRCLE').map(j=>[j.e,f])));
 assert(wallByEdge.size===8);
 const result=caps.map(cap=>{
  const n=normal(cap),x=raw(S(cap),'x_axis');
  assert(sq(n)===units&&sq(x)===units&&dot(n,x)===0n);
  const loops=framed(cap).map(lp=>{
   assert(lp.length===4);
   const j=lp.findIndex(x=>x.c.name==='CIRCLE');
   const template=[0,1,2,3].map(i=>lp[(j+i)%4]);
   const lines=[line(template[1]),line(template[3])];
   const arcs=[template[0],template[2]].map(k=>{
    const wall=wallByEdge.get(k.e),s=S(wall),A=raw(s,'axis'),U=raw(s,'x_axis'),[R]=raw(s,'radius',1);
    assert(sq(A)===units&&sq(U)===units&&dot(A,U)===0n&&zero(cross(A,n)));
    if(bodyAxis)assert(zero(cross(bodyAxis,A)));else bodyAxis=A;
    return {...circle(k,A,R,O(wall)),wall,R};
   });
   const [a,b]=arcs, D=subtract(b.C,a.C);
   assert(a.R===b.R&&!zero(D)&&dot(D,n)===0n&&dot(D,a.radial)===0n);
   assert(equal(add(a.B,D),b.A)&&equal(add(a.A,D),b.B));
   const outward=a.sg*sign(dot(a.n,n));
   assert(b.sg*sign(dot(b.n,n))===outward&&signOfFace(a.wall)===outward&&signOfFace(b.wall)===outward);
   assert(dot(mul(cross(a.n,a.radial),a.sg),D)<0n&&dot(mul(cross(b.n,b.radial),b.sg),D)>0n);
   assert([...arcs.flatMap(c=>[c.C,c.A,c.B]),...lines.flatMap(l=>[l.A,l.B])].every(P=>dot(subtract(P,O(cap)),n)===0n));
   return {arcs,lines,outward,D};
  });
  const outer=loops.find(a=>a.outward===1),hole=loops.find(a=>a.outward===-1);
  assert(outer&&hole);
  const [a,b]=outer.arcs, D=outer.D, margin=a.R-hole.arcs[0].R;
  assert(margin>0n);
  const D2=sq(D);
  const margins=hole.arcs.map(h=>{
   const delta=subtract(h.C,a.C),t=dot(delta,D);
   if(t<=0n)return [0,sq(delta)<margin*margin];
   if(t>=D2)return [2,sq(subtract(h.C,b.C))<margin*margin];
   return [1,sq(cross(delta,D))<margin*margin*D2];
  });
  assert(margins.every(x=>x[1]));
  return {cap,n,outer,hole,margins};
 });
 const [z0,z1]=result;
 const center0=z0.outer.arcs[0];
 const center1=z1.outer.arcs.find(z=>z.wall.face===center0.wall.face);assert(center1);
 const T=subtract(center1.C,center0.C);
 assert(!zero(T)&&zero(cross(T,bodyAxis))&&dot(z0.n,T)<0n&&dot(z1.n,T)>0n);
 assert(dot(z0.n,mul(T,-1))>0n&&dot(z1.n,mul(T,-1))<0n);
 const visits=faces.flatMap(f=>framed(f).flat()),by=new Map();
 for(const j of visits){const a=by.get(j.e)??[];a.push(j);by.set(j.e,a);}
 assert(by.size===24&&g.nodes.filter(j=>j.type===16&&ptr(j,'owner')===body.ptr).length===24);
 assert([...by.values()].every(([a,b,...c])=>b&&!c.length&&a.f===b.q&&a.q===b.f));
 const pick=(a,b,j)=>j.a===a&&j.b===b||j.a===b&&j.b===a;
 const capLinks=[], usedPlanar=new Set(), usedAxial=new Set();
 for(const role of ['outer','hole']){
  const u=z0[role],v=z1[role],pairs=new Map();
  const w=[];
  for(const a of u.arcs){
   const b=v.arcs.find(j=>j.wall.face===a.wall.face);
   assert(b&&equal(add(a.C,T),b.C)&&a.R===b.R);
   const wall=framed(a.wall)[0], gener=[];
   for(const [va,pa] of [[a.a,a.A],[a.b,a.B]]){
    const cand=[[b.a,b.A],[b.b,b.B]].filter(([vb,pb])=>equal(add(pa,T),pb));
    assert(cand.length===1&&!pairs.has(va));const [[vb]]=cand;pairs.set(va,vb);
    const lin=wall.find(j=>j.c.name==='LINE'&&pick(va,vb,j));assert(lin);
    gener.push(line(lin).e);usedAxial.add(lin.e);
   }
   assert(same(wall.map(j=>j.e),[a.e,b.e,...gener]));
   w.push([a.wall.face,a.e,b.e,...gener]);
  }
  const l=[];
  for(const a of u.lines){
   const b=v.lines.find(j=>pick(pairs.get(a.a),pairs.get(a.b),j));assert(b);
   const face=planes.find(f=>framed(f)[0].some(j=>j.e===a.e));assert(face&&!usedPlanar.has(face.face));
   usedPlanar.add(face.face);
   const side=framed(face)[0], n=normal(face),x=raw(S(face),'x_axis');
   assert(sq(n)===units&&sq(x)===units&&dot(n,x)===0n);
   assert(side.every(j=>[line(j).A,j.B].every(P=>dot(subtract(P,O(face)),n)===0n)));
   const ga=side.find(j=>pick(a.a,pairs.get(a.a),j));
   const gb=side.find(j=>pick(a.b,pairs.get(a.b),j));
   assert(ga&&gb&&same(side.map(j=>j.e),[a.e,b.e,ga.e,gb.e]));
   assert(usedAxial.has(ga.e)&&usedAxial.has(gb.e));
   // The midpoint of the profile spine is strictly inside that stadium.
   const C2=add(u.arcs[0].C,u.arcs[1].C);
   assert(sign(dot(subtract(C2,mul(O(face),2)),n))===-u.outward);
   l.push([face.face,a.e,b.e,ga.e,gb.e]);
  }
  capLinks.push({role,curvedWalls:w,planarWalls:l});
 }
 assert(usedPlanar.size===4&&usedAxial.size===8);
 return {status:'exact native stadium extrusion with a stadium through-slot',
  body:body.ptr,caps:result.map(z=>({face:z.cap.face,marginEndpointProjectionRoles:z.margins.map(x=>x[0])})),
  capLinks,faces:faces.length,edges:by.size,vertices:16,oppositeArcRefused:true,
  swappedCapsRefused:true,slotDiskContainmentStrict:true};
}
