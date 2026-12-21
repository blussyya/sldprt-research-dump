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
 assert(top.regions===2&&top.shells===2&&top.vertices===24&&top.vertexLinks.interiorCycle===24&&!Object.keys(top.failures).length);
 assert(top.regionShells.length===2&&top.regionShells.every(row=>row[2][0]===1&&row[2][1]===null));
 const walls=faces.filter(f=>f.surface==='cylinder'),planes=faces.filter(f=>f.surface==='plane');
 assert(walls.length===4&&planes.length===16);
 const A=raw(S(walls[0]),'axis'),A2=sq(A);
 assert(A2===units);
 const caps=[],sides=[];
 for(const f of planes){
  const n=normal(f),X=raw(S(f),'x_axis');
  assert(sq(n)===units&&sq(X)===units&&dot(n,X)===0n);
  if(zero(cross(n,A)))caps.push(f);
  else{assert(dot(n,A)===0n);sides.push(f);}
 }
 assert(caps.length===4&&sides.length===12);
 function project(p){return p.map((v,i)=>v*A2-A[i]*dot(p,A));}
 const wByEdge=new Map();
 for(const w of walls){
  const ax=raw(S(w),'axis'),cx=raw(S(w),'x_axis'),[r]=raw(S(w),'radius',1);
  assert(sq(ax)===units&&sq(cx)===units&&dot(ax,cx)===0n&&zero(cross(A,ax))&&signOfFace(w)===-1);
  const ll=framed(w);
  assert(ll.length===2&&ll.every(l=>l.length===1&&!l[0].a&&!l[0].b));
  const rr=ll.map(([j])=>{
   const v=circle(j,ax,r,O(w));
   return {...v,P:project(v.C),z:dot(v.C,A),R:r*A2};
  }).sort((a,b)=>sign(a.z-b.z));
  assert(rr[0].z<rr[1].z&&equal(rr[0].P,rr[1].P));
  assert(rr.every((e,i)=>sign(dot(e.n,A))*e.sg===(i?1:-1)));
  for(const x of rr){assert(!wByEdge.has(x.e));wByEdge.set(x.e,{...x,wall:w.face});}
 }
 function rect(links,n,o){
  assert(links.length===4&&links.every(j=>j.c.name==='LINE'));
  links.forEach(line);
  const v=links.map(j=>j.A),t=v.map((p,i)=>subtract(v[(i+1)%4],p));
  assert(v.every(x=>dot(subtract(x,o),n)===0n));
  assert(!zero(t[0])&&!zero(t[1])&&dot(t[0],t[1])===0n&&equal(t[0],mul(t[2],-1))&&equal(t[1],mul(t[3],-1)));
  const order=sign(dot(cross(t[0],t[1]),n));
  assert(order);
  return {v,t,links,w:order,n,proj:v.map(project)};
 }
 const capData=caps.map(f=>{
  const n=normal(f),o=O(f),z=dot(o,A),q=sign(dot(n,A));
  const rings=[],rects=[];
  for(const ll of framed(f)){
   if(ll.length===1){
    const [j]=ll,w=wByEdge.get(j.e);
    assert(w&&w.f===j.q&&w.q===j.f&&w.z===z&&dot(subtract(w.C,o),n)===0n&&sign(dot(w.n,n))*j.sg===-1);
    rings.push(w);
   }else rects.push(rect(ll,n,o));
  }
  const outer=rects.filter(r=>r.w===1),inner=rects.filter(r=>r.w===-1);
  assert(outer.length===1);
  return {face:f.face,q,n,z,outer:outer[0],inner,rings};
 }).sort((a,b)=>sign(a.z-b.z));
 const [lo,join,...ends]=capData;
 assert(lo.z<join.z&&ends.every(e=>e.z>join.z&&e.q===1)&&lo.q===-1&&join.q===1);
 assert(!lo.inner.length&&join.inner.length===2&&lo.rings.length===4&&join.rings.length===4&&ends.every(e=>!e.inner.length&&!e.rings.length));
 function translated(a,b,T,level){
  const aa=a.v.map(p=>add(p,T));
  const map=aa.map(p=>b.v.findIndex(q=>equal(p,q)));
  if(map.some(i=>i<0)||new Set(map).size!==4)return null;
  assert(dot(T,A)===level&&zero(cross(T,A)));
  return map;
 }
 function match(a,b,level){
  const T=subtract(b.v.find(v=>equal(project(v),project(a.v[0]))),a.v[0]);
  return {T,map:translated(a,b,T,level)};
 }
 const usedFaces=new Set(),usedGener=new Set(), bands=[];
 function wallProof(a,b,level){
  const {T,map}=match(a,b,level);assert(map);
  const planeWalls=[];
  const E=a.links.flatMap((l,i)=>{
   const c=sides.filter(f=>framed(f)[0].some(j=>j.e===l.e));
   assert(c.length===1&&!usedFaces.has(c[0].face));
   const [face]=c,n=normal(face),x=O(face),ll=framed(face)[0];
   assert(ll.length===4&&ll.every(j=>j.c.name==='LINE'));
   ll.forEach(line);
   assert(ll.flatMap(j=>[j.A,j.B]).every(p=>dot(subtract(p,x),n)===0n));
   const v=a.links[i].a,w=a.links[(i+1)%4].a;
   const V=b.links[map[i]].a,W=b.links[map[(i+1)%4]].a;
   function sameAB(j,p,q){return j.a===p&&j.b===q||j.a===q&&j.b===p;}
   const other=b.links.find(j=>sameAB(j,V,W)),av=ll.find(j=>sameAB(j,v,V)),bw=ll.find(j=>sameAB(j,w,W));
   assert(other&&av&&bw&&same(ll.map(j=>j.e),[l.e,other.e,av.e,bw.e]));
   const center4=a.v.reduce(add,[0n,0n,0n]);
   assert(dot(subtract(center4,mul(x,4)),n)<0n);
   usedFaces.add(face.face);planeWalls.push([face.face,l.e,other.e,av.e,bw.e]);
   usedGener.add(av.e);usedGener.add(bw.e);
   return [av.e,bw.e];
  });
  assert(new Set(E).size===4);bands.push(planeWalls);
  return T;
 }
 const T=wallProof(lo.outer,join.outer,join.z-lo.z);
 const matchedBores=lo.rings.map(r=>{
  const a=join.rings.find(z=>z.wall===r.wall);
  assert(a&&a.R===r.R&&equal(add(r.C,T),a.C));
  return [r.wall,r.e,a.e];
 });
 const connections=[], wrongTerminalPairRejected=[];
 for(const x of join.inner){
  const eligible=ends.filter(y=>x.proj.every(p=>y.outer.proj.some(q=>equal(p,q))));
  assert(eligible.length===1);
  const [e]=eligible;
  const [other]=ends.filter(y=>y!==e);
  assert(other&&!x.proj.some(p=>other.outer.proj.some(q=>equal(p,q))));
  wrongTerminalPairRejected.push([x.links[0].e,other.face]);
  wallProof(x,e.outer,e.z-join.z);
  connections.push([x.links.map(j=>j.e),e.face]);
 }
 assert(new Set(connections.map(x=>x[1])).size===ends.length);
 assert(usedFaces.size===12&&usedGener.size===12);
 function insideRect(rect,p,r=0n){
  return rect.proj.every((v,i)=>{
   const t=subtract(rect.proj[(i+1)%4],v),N=mul(cross(A,t),sign(dot(cross(rect.t[0],rect.t[1]),A)));
   const d=dot(subtract(p,v),N);
   return d>0n&&d*d>r*r*sq(N);
  });
 }
 const bores=lo.rings;
 const circlesFit=bores.every(b=>insideRect(lo.outer,b.P,b.R));
 assert(circlesFit);
 for(let i=0;i<bores.length;i++)for(let j=i+1;j<bores.length;j++)assert(sq(subtract(bores[i].P,bores[j].P))>(bores[i].R+bores[j].R)**2n);
 assert(join.inner.every(q=>q.proj.every(v=>insideRect(join.outer,v))));
 const [a,b]=join.inner;
 const axes=[a,b].flatMap(r=>[subtract(r.proj[1],r.proj[0]),subtract(r.proj[3],r.proj[0])]);
 const ext=(r,n)=>r.proj.map(p=>dot(p,n)).sort((a,b)=>sign(a-b));
 assert(axes.some(n=>{const u=ext(a,n),v=ext(b,n);return u[3]<v[0]||v[3]<u[0];}));
 for(const p of join.inner){
  const v=p.proj[0],a=subtract(p.proj[1],v),b=subtract(p.proj[3],v),aa=sq(a),bb=sq(b);
  for(const c of bores){
   const u=subtract(c.P,v),x=dot(u,a),y=dot(u,b);
   const off=(o,d)=>o<0n?o:o>d?o-d:0n;
   const dx=off(x,aa),dy=off(y,bb);
   assert(dx*dx*bb+dy*dy*aa>c.R*c.R*aa*bb);
  }
 }
 const visits=faces.flatMap(f=>framed(f).flat()),by=new Map();
 for(const j of visits){const a=by.get(j.e)??[];a.push(j);by.set(j.e,a);}
 assert(by.size===44&&g.nodes.filter(j=>j.type===16&&ptr(j,'owner')===body.ptr).length===44);
 assert([...by.values()].every(([a,b,...c])=>b&&!c.length&&a.f===b.q&&a.q===b.f));
 assert(lo.q!==1&&join.q!==-1&&ends.every(e=>e.q!==-1));
 return {status:'exact rectangular plate with four bores and two separately bounded rectangular projections',
  caps:capData.map(p=>[p.face,p.q,p.outer.links.map(j=>j.e),p.inner.map(r=>r.links.map(j=>j.e)),p.rings.map(j=>j.e)]),
  matchedBores,connections,bands,faces:faces.length,edges:by.size,vertices:24,
  strictContainment:{bores:4,borePairs:6,rectangles:2,rectanglePairs:1,rectangleBorePairs:8},
  oppositeCapSignRefused:true,wrongTerminalPairRejected};
}
