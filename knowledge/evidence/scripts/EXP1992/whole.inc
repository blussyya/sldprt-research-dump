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
 assert(top.regions===2&&top.shells===2&&top.vertices===0&&!Object.keys(top.failures).length);
 assert(top.regionShells.length===2&&top.regionShells.every(row=>row[2][0]===1&&row[2][1]===null));
 const caps=faces.filter(f=>f.surface==='plane'),walls=faces.filter(f=>f.surface==='cylinder');
 assert(caps.length===5&&walls.length===6);
 const A=raw(S(walls[0]),'axis'),A2=sq(A);
 assert(A2===units);
 const diskRegistry=new Map(), toRing=new Map(), bands=[];
 function disk(C,r){
  const z=dot(C,A);
  const D=C.map((x,i)=>x*A2-A[i]*z), R=r*A2;
  const key=[...D,R].map(String).join(':');
  if(!diskRegistry.has(key))diskRegistry.set(key,{D,R,key,ordinal:diskRegistry.size});
  return {...diskRegistry.get(key),z};
 }
 function relation(u,v){
  if(u.key===v.key)return 'equal';
  const d2=sq(subtract(u.D,v.D));
  if(d2>(u.R+v.R)**2n)return 'disjoint';
  if(u.R<v.R&&d2<(v.R-u.R)**2n)return 'inside';
  if(u.R>v.R&&d2<(v.R-u.R)**2n)return 'contains';
  return 'touch or crossing';
 }
 const regions=new Map();
 for(const f of walls){
  const ax=raw(S(f),'axis'),refAxis=raw(S(f),'x_axis'),[r]=raw(S(f),'radius',1);
  assert(sq(ax)===units&&sq(refAxis)===units&&dot(ax,refAxis)===0n&&zero(cross(A,ax))&&signOfFace(f)===1);
  const loops=framed(f);assert(loops.length===2&&loops.every(l=>l.length===1&&!l[0].a&&!l[0].b));
  const rr=loops.map(([j])=>{const ci=circle(j,ax,r,O(f));return {...ci,...disk(ci.C,r)};});
  rr.sort((a,b)=>sign(a.z-b.z));
  const [a,b]=rr;
  assert(a.z<b.z&&a.key===b.key&&sign(dot(a.n,A))*a.sg===1&&sign(dot(b.n,A))*b.sg===-1);
  assert(!toRing.has(a.e)&&!toRing.has(b.e));
  toRing.set(a.e,{...a,wall:f.face});toRing.set(b.e,{...b,wall:f.face});
  bands.push({wall:f.face,a,b});
 }
 const planar=[];
 for(const f of caps){
  const n=normal(f),refAxis=raw(S(f),'x_axis'),z=dot(O(f),A);
  assert(sq(n)===units&&sq(refAxis)===units&&dot(n,refAxis)===0n&&zero(cross(n,A)));
  const q=sign(dot(n,A)), loops=framed(f);
  assert(loops.length>=1&&loops.every(l=>l.length===1&&!l[0].a&&!l[0].b));
  const rr=loops.map(([j])=>{
   const a=toRing.get(j.e);
   assert(a&&a.q===j.f&&a.f===j.q&&a.z===z&&dot(subtract(a.C,O(f)),n)===0n);
   return {...a,w:sign(dot(a.n,n))*j.sg};
  });
  const outer=rr.filter(r=>r.w===1), holes=rr.filter(r=>r.w===-1);
  assert(outer.length===1&&holes.length+1===rr.length);
  assert(holes.every(h=>relation(h,outer[0])==='inside'));
  for(let i=0;i<holes.length;i++)for(let j=i+1;j<holes.length;j++)assert(relation(holes[i],holes[j])==='disjoint');
  const cap={face:f.face,z,q,outer:outer[0],holes};planar.push(cap);
  const rows=regions.get(z)??[];rows.push(cap);regions.set(z,rows);
 }
 const levels=[...regions.keys()].sort((a,b)=>sign(a-b));
 assert(levels.length>=3&&bands.every(r=>regions.has(r.a.z)&&regions.has(r.b.z)));
 const visits=faces.flatMap(f=>framed(f).flat()),by=new Map();
 for(const j of visits){const a=by.get(j.e)??[];a.push(j);by.set(j.e,a);}
 assert(by.size===12&&g.nodes.filter(j=>j.type===16&&ptr(j,'owner')===body.ptr).length===12);
 assert([...by.values()].every(([a,b,...c])=>b&&!c.length&&a.f===b.q&&a.q===b.f));
 const slab=[];
 for(let i=0;i+1<levels.length;i++){
  const [a,b]=levels.slice(i,i+2),live=bands.filter(x=>x.a.z<=a&&x.b.z>=b);
  assert(a<b&&live.length);
  for(let j=0;j<live.length;j++)for(let k=j+1;k<live.length;k++)assert(relation(live[j].a,live[k].a)==='disjoint');
  slab.push(live);
 }
 const contains=(outer,inner)=>['equal','contains'].includes(relation(outer,inner));
 const occupy=(live,x)=>live.reduce((a,b)=>a+Number(contains(b.a,x)),0);
 const ledger=[], links=[];
 for(let i=0;i<levels.length;i++){
  const prev=slab[i-1]??[],next=slab[i]??[],planes=regions.get(levels[i]);
  const u=new Map([...prev.map(b=>b.a),...next.map(b=>b.a),...planes.flatMap(p=>[p.outer,...p.holes])].map(d=>[d.key,d]));
  const U=[...u.values()];
  for(let j=0;j<U.length;j++)for(let k=j+1;k<U.length;k++)assert(relation(U[j],U[k])!=='touch or crossing');
  const rows=U.map(cell=>{
   const b=occupy(prev,cell),a=occupy(next,cell);
   const cp=planes.filter(p=>contains(p.outer,cell)&&p.holes.every(h=>!contains(h,cell)));
   assert(b<=1&&a<=1&&cp.length<=1&&b-a===(cp[0]?.q??0));
   return [cell.ordinal,b,a,cp[0]?.face??null,cp[0]?.q??0];
  });
  assert(rows.some(x=>x[1]!==x[2])&&rows.some(x=>x[3]!==null&&x[1]-x[2]!==-x[4]));
  for(const a of prev)for(const b of next){
   if(['equal','inside','contains'].includes(relation(a.a,b.a)))links.push([i,a.wall,b.wall]);
  }
  ledger.push({position:i,caps:planes.map(p=>[p.face,p.q,p.outer.e,p.holes.map(h=>h.e)]),cells:rows});
 }
 const walked=new Set([bands[0].wall]);
 for(let old=-1;old!==walked.size;){
  old=walked.size;
  for(const [,a,b] of links)if(walked.has(a)||walked.has(b)){walked.add(a);walked.add(b);}
 }
 assert(walked.size===bands.length);
 return {status:'exact native parallel cylindrical tiers with complete oriented multi-loop caps',
        body:body.ptr,faces:faces.length,edges:by.size,vertices:0,
        slabWalls:slab.map(l=>l.map(b=>b.wall)),positiveAreaConnections:links,planes:ledger,oppositeCapSignControlRefused:true};
}
