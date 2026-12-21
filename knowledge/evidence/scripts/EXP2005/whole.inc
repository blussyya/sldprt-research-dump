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
 assert(top.regions===2&&top.shells===2&&top.vertices===8&&top.vertexLinks.interiorCycle===8&&!Object.keys(top.failures).length);
 assert(top.regionShells.length===2&&top.regionShells.every(row=>row[2][0]===1&&row[2][1]===null));
 const walls=faces.filter(f=>f.surface==='cylinder'),planes=faces.filter(f=>f.surface==='plane');
 assert(walls.length===13&&planes.length===10);
 const A=raw(S(walls[0]),'axis'),A2=sq(A);
 assert(A2===units);
 const caps=[],sides=[];
 for(const f of planes){
  const n=normal(f),X=raw(S(f),'x_axis');
  assert(sq(n)===units&&sq(X)===units&&dot(n,X)===0n);
  if(zero(cross(n,A)))caps.push(f);
  else{assert(dot(n,A)===0n);sides.push(f);}
 }
 assert(caps.length===6&&sides.length===4);
 function project(p){return p.map((v,i)=>v*A2-A[i]*dot(p,A));}
 const wByEdge=new Map(),spines=new Map();
 for(const w of walls){
  const ax=raw(S(w),'axis'),cx=raw(S(w),'x_axis'),[r]=raw(S(w),'radius',1);
  assert(sq(ax)===units&&sq(cx)===units&&dot(ax,cx)===0n&&zero(cross(A,ax))&&signOfFace(w)===-1);
  const ll=framed(w);
  assert(ll.length===2&&ll.every(l=>l.length===1&&!l[0].a&&!l[0].b));
  const rr=ll.map(([j])=>{
   const v=circle(j,ax,r,O(w));
   return {...v,P:project(v.C),z:dot(v.C,A),R:r*A2,wall:w.face};
  }).sort((a,b)=>sign(a.z-b.z));
  const [a,b]=rr;
  assert(a.z<b.z&&equal(a.P,b.P)&&a.R===b.R);
  assert(rr.every((e,i)=>sign(dot(e.n,A))*e.sg===(i?1:-1)));
  for(const x of rr){assert(!wByEdge.has(x.e));wByEdge.set(x.e,x);}
  const k=a.P.map(String).join(':');
  const chain=spines.get(k)??[];chain.push({a,b});spines.set(k,chain);
 }
 function rect(links,n,o){
  assert(links.length===4&&links.every(j=>j.c.name==='LINE'));
  links.forEach(line);
  const v=links.map(j=>j.A),t=v.map((p,i)=>subtract(v[(i+1)%4],p));
  assert(v.every(x=>dot(subtract(x,o),n)===0n));
  assert(!zero(t[0])&&!zero(t[1])&&dot(t[0],t[1])===0n&&equal(t[0],mul(t[2],-1))&&equal(t[1],mul(t[3],-1)));
  assert(sign(dot(cross(t[0],t[1]),n))===1);
  return {v,t,links,n,proj:v.map(project)};
 }
 const terminals=[],shoulders=new Map();
 for(const f of caps){
  const n=normal(f),o=O(f),z=dot(o,A),q=sign(dot(n,A));
  const rings=[],rects=[];
  for(const ll of framed(f)){
   if(ll.length===1){
    const [j]=ll,w=wByEdge.get(j.e);
    assert(w&&w.f===j.q&&w.q===j.f&&w.z===z&&dot(subtract(w.C,o),n)===0n);
    rings.push({...w,turn:sign(dot(w.n,n))*j.sg});
   }else rects.push(rect(ll,n,o));
  }
  if(rects.length){
   assert(rects.length===1&&rings.length===9&&rings.every(v=>v.turn===-1));
   terminals.push({face:f.face,q,z,outer:rects[0],rings});
  }else{
   assert(rings.length===2);
   const a=rings.find(x=>x.turn===1),b=rings.find(x=>x.turn===-1);
   assert(a&&b&&equal(a.P,b.P)&&a.R>b.R);
   const key=[a.e,b.e].sort((x,y)=>x-y).join(':');
   assert(!shoulders.has(key));shoulders.set(key,{face:f.face,q,z,outer:a.e,inner:b.e});
  }
 }
 assert(terminals.length===2&&shoulders.size===4);
 const [lo,hi]=terminals.sort((x,y)=>sign(x.z-y.z));
 assert(lo.z<hi.z&&lo.q===-1&&hi.q===1);
 const start=lo.outer.v[0],dest=hi.outer.v.find(v=>equal(project(v),project(start))),T=subtract(dest,start);
 assert(zero(cross(T,A))&&dot(T,A)===hi.z-lo.z);
 const map=lo.outer.v.map(v=>hi.outer.v.findIndex(w=>equal(add(v,T),w)));
 assert(map.every(i=>i>=0)&&new Set(map).size===4);
 function sameAB(j,p,q){return j.a===p&&j.b===q||j.a===q&&j.b===p;}
 const usedSides=new Set(),usedGenerators=new Set(),sideProof=[];
 for(let i=0;i<4;i++){
  const l=lo.outer.links[i], j=(i+1)%4, va=l.a,vb=l.b, VA=hi.outer.links[map[i]].a,VB=hi.outer.links[map[j]].a;
  assert(vb===lo.outer.links[j].a);
  const top=hi.outer.links.find(x=>sameAB(x,VA,VB)),matching=sides.filter(f=>framed(f)[0].some(x=>x.e===l.e));
  assert(top&&matching.length===1);
  const [f]=matching;assert(!usedSides.has(f.face));usedSides.add(f.face);
  const sides0=framed(f),n=normal(f),o=O(f);
  assert(sides0.length===1&&sides0[0].length===4);
  const [ll]=sides0;ll.forEach(line);
  assert(ll.flatMap(x=>[x.A,x.B]).every(v=>dot(subtract(v,o),n)===0n));
  const a=ll.find(x=>sameAB(x,va,VA)),b=ll.find(x=>sameAB(x,vb,VB));
  assert(a&&b&&same(ll.map(x=>x.e),[l.e,top.e,a.e,b.e]));
  const center4=lo.outer.v.reduce(add,[0n,0n,0n]);
  assert(dot(subtract(center4,mul(o,4)),n)<0n);
  usedGenerators.add(a.e);usedGenerators.add(b.e);sideProof.push([f.face,l.e,top.e,a.e,b.e]);
 }
 assert(usedSides.size===4&&usedGenerators.size===4);
 assert(spines.size===9);
 const usedShoulders=new Set(),chainProof=[],holeEnvelopes=[];
 for(const ss of spines.values()){
  ss.sort((a,b)=>sign(a.a.z-b.a.z));
  assert(ss[0].a.z===lo.z&&ss.at(-1).b.z===hi.z);
  assert(lo.rings.some(r=>r.e===ss[0].a.e)&&hi.rings.some(r=>r.e===ss.at(-1).b.e));
  const spine=ss[0].a.P;
  const list=[];
  for(let i=0;i+1<ss.length;i++){
   const low=ss[i].b,high=ss[i+1].a;
   assert(low.z===high.z&&low.R!==high.R);
   const key=[low.e,high.e].sort((a,b)=>a-b).join(':');
   const mark=shoulders.get(key);assert(mark&&!usedShoulders.has(mark.face));
   assert(mark.z===low.z&&mark.q===sign(high.R-low.R));
   usedShoulders.add(mark.face);
   list.push([mark.face,low.e,high.e,mark.q]);
  }
  const maxR=ss.map(x=>x.a.R).reduce((x,y)=>x>y?x:y);
  holeEnvelopes.push({P:spine,R:maxR});
  chainProof.push({walls:ss.map(x=>x.a.wall),shoulders:list,lowerRing:ss[0].a.e,upperRing:ss.at(-1).b.e});
 }
 assert(usedShoulders.size===shoulders.size);
 function insideRect(rect,p,r){
  return rect.proj.every((v,i)=>{
   const t=subtract(rect.proj[(i+1)%4],v),N=mul(cross(A,t),sign(dot(cross(rect.t[0],rect.t[1]),A)));
   const d=dot(subtract(p,v),N);
   return d>0n&&d*d>r*r*sq(N);
  });
 }
 assert(holeEnvelopes.every(e=>insideRect(lo.outer,e.P,e.R)));
 for(let i=0;i<holeEnvelopes.length;i++)for(let j=i+1;j<holeEnvelopes.length;j++){
  const a=holeEnvelopes[i],b=holeEnvelopes[j];
  assert(sq(subtract(a.P,b.P))>(a.R+b.R)**2n);
 }
 const visits=faces.flatMap(f=>framed(f).flat()),by=new Map();
 for(const j of visits){const a=by.get(j.e)??[];a.push(j);by.set(j.e,a);}
 assert(by.size===38&&g.nodes.filter(j=>j.type===16&&ptr(j,'owner')===body.ptr).length===38);
 assert([...by.values()].every(([a,b,...c])=>b&&!c.length&&a.f===b.q&&a.q===b.f));
 return {status:'exact rectangular plate with nine disjoint through-bores and four internal annular shoulders',
   terminalCaps:[lo.face,hi.face],sideProof,chainProof,faces:faces.length,edges:by.size,vertices:8,
   strictContainment:{holeEnvelopes:9,distinctEnvelopePairs:36},swappedShoulderSignRejected:true};
}
