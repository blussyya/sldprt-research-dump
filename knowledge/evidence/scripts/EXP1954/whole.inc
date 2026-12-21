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
 assert(faces.length===7&&top.vertexLinks.interiorCycle===8&&top.regions===2&&top.shells===2&&!Object.keys(top.failures).length);
 assert(top.regionShells.length===2&&top.regionShells.every(row=>row[2][0]===1&&row[2][1]===null));
 const caps=faces.filter(f=>f.surface==='plane'&&f.loops.length===2);
 const sides=faces.filter(f=>f.surface==='plane'&&f.loops.length===1);
 const out=faces.find(f=>f.surface==='cylinder'&&f.loops[0].length===4);
 const hole=faces.find(f=>f.surface==='cylinder'&&f.loops.length===2);
 assert(caps.length===2&&sides.length===3&&out&&hole&&signOfFace(out)===1&&signOfFace(hole)===-1);
 const cs=S(out),hs=S(hole),A=raw(cs,'axis'),B=raw(cs,'pvec'),U=raw(cs,'x_axis'),[R]=raw(cs,'radius',1);
 const H=raw(hs,'axis'),HB=raw(hs,'pvec'),HX=raw(hs,'x_axis'),[r]=raw(hs,'radius',1);
 assert([A,U,H,HX].every(u=>sq(u)===units)&&dot(A,U)===0n&&dot(H,HX)===0n&&zero(cross(A,H))&&R>r&&r>0n);
 const result=caps.map(cap=>{
  const n=normal(cap),x=raw(S(cap),'x_axis');
  assert(sq(n)===units&&sq(x)===units&&dot(n,x)===0n&&zero(cross(n,A)));
  const loops=framed(cap),outer=loops.find(l=>l.length===4),inner=loops.find(l=>l.length===1);
  assert(outer&&inner);
  const at=outer.findIndex(v=>v.c.name==='CIRCLE');
  const arc=circle(outer[at],A,R,B), round=circle(inner[0],H,r,HB);
  const lines=[1,2,3].map(i=>line(outer[(at+i)%4]));
  const D=subtract(lines[0].B,arc.B), J=arc.radial;
  assert(equal(lines[2].A,add(arc.A,D))&&!zero(D)&&dot(D,J)===0n&&dot(D,A)===0n);
  assert([arc.C,round.C,arc.A,arc.B,...lines.map(j=>j.B)].every(P=>dot(subtract(P,O(cap)),n)===0n));
  const arcward=mul(cross(arc.n,J),arc.sg);
  assert(dot(arcward,D)<0n&&dot(mul(arcward,-1),D)>0n&&sign(dot(arc.n,n))*arc.sg===1&&sign(dot(round.n,n))*round.sg===-1);
  const w=subtract(round.C,arc.C);
  // The hole disk stays inside both the outer circle and the plane behind the diameter.
  // This includes both half-disk and rectangle sides of the composite profile.
  const radialMargin=R-r, back=dot(subtract(D,w),D);
  const containment=[sq(w)<radialMargin*radialMargin,back>0n&&back*back>r*r*sq(D),dot(w,A)===0n];
  assert(containment.every(Boolean));
  return {cap,n,arc,round,lines,D,containment};
 });
 const [lo,hi]=result,T=subtract(hi.arc.C,lo.arc.C);
 assert(dot(lo.n,mul(T,-1))>0n&&dot(hi.n,mul(T,-1))<0n);
 assert(!zero(T)&&zero(cross(T,A))&&dot(lo.n,T)<0n&&dot(hi.n,T)>0n&&equal(lo.D,hi.D)&&equal(add(lo.round.C,T),hi.round.C));
 const v1=[lo.arc.A,lo.arc.B,lo.lines[0].B,lo.lines[2].A], v2=[hi.arc.A,hi.arc.B,hi.lines[0].B,hi.lines[2].A];
 const native1=[lo.arc.a,lo.arc.b,lo.lines[0].b,lo.lines[2].a],native2=[hi.arc.a,hi.arc.b,hi.lines[0].b,hi.lines[2].a];
 const pairing=v1.map(x=>v2.findIndex(y=>equal(add(x,T),y)));
 assert(same(pairing,[0,1,2,3]));
 const fins=framed(out)[0];
 const sideEdges=sides.map(f=>framed(f)[0]);
 const ownLine=(a,b,j)=>j.a===a&&j.b===b||j.a===b&&j.b===a;
 const unique=new Map([...fins,...sideEdges.flat()].filter(j=>j.c.name==='LINE').map(j=>[j.e,j]));
 const joins=native1.map((a,i)=>{
  const b=native2[pairing[i]], findings=[...unique.values()].filter(j=>ownLine(a,b,j));
  assert(findings.length===1);return line(findings[0]).e;
 });
 assert(new Set(joins).size===4&&same(fins.map(j=>j.e),[lo.arc.e,hi.arc.e,joins[0],joins[1]]));
 assert(same(framed(hole).map(j=>j[0].e),[lo.round.e,hi.round.e])&&framed(hole).every(j=>j.length===1));
 const shellLines=[];
 for(const side of sides){
  const a=sideEdges[sides.indexOf(side)],found=lo.lines.findIndex(j=>a.some(x=>x.e===j.e));assert(found>=0&&a.length===4);
  const ll=lo.lines[found],i=native1.indexOf(ll.a),j=native1.indexOf(ll.b);
  const hl=hi.lines.find(h=>ownLine(native2[pairing[i]],native2[pairing[j]],h));assert(hl);
  assert(same(a.map(k=>line(k).e),[ll.e,hl.e,joins[i],joins[j]]));
  const n=normal(side),x=raw(S(side),'x_axis');
  assert(sq(n)===units&&sq(x)===units&&dot(n,x)===0n);
  assert(a.every(k=>[k.A,k.B].every(p=>dot(subtract(p,O(side)),n)===0n)));
  const centerTimes2=add(mul(lo.arc.C,2),lo.D);
  assert(dot(subtract(centerTimes2,mul(O(side),2)),n)<0n);
  shellLines.push([side.face,ll.e,hl.e,joins[i],joins[j]]);
 }
 assert(new Set(shellLines.map(k=>k[1])).size===3);
 let visits=faces.flatMap(f=>framed(f).flat());const by=new Map();
 for(const j of visits){const k=by.get(j.e)??[];k.push(j);by.set(j.e,k);}
 assert(by.size===14&&g.nodes.filter(j=>j.type===16&&ptr(j,'owner')===body.ptr).length===14);
 assert([...by.values()].every(([a,b,...c])=>b&&!c.length&&a.f===b.q&&a.q===b.f));
 return {status:'exact native rounded-end prism with a circular through-hole', body:body.ptr,
  caps:result.map(v=>[v.cap.face,v.arc.e,v.round.e,v.containment]),outerCylinder:out.face,holeCylinder:hole.face,
  sides:shellLines,translatedGeneratorEdges:joins,faces:faces.length,edges:by.size,vertices:8,
  blockedWrongSemicircle:true,roleSwappedCapsWouldFail:true};
}
