'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto'),zlib=require('node:zlib');
const [R,ORI,NET,SC]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const H=require(R+'/src/container/history');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const hash=x=>createHash('sha256').update(x).digest('hex');
const G=Buffer.from(P.GUID),codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
const [original,net]=JSON.parse(fs.readFileSync(SC));
const result=[];
const BITS=Buffer.alloc(8),MASK=(1n<<52n)-1n,unit=1n<<1074n;
function exact(x){
 BITS.writeDoubleLE(x);const b=BITS.readBigUInt64LE(),e=Number(b>>52n&2047n),m=b&MASK;
 const v=e?(m|(1n<<52n))<<BigInt(e-1):m;
 return b>>63n?-v:v;
}
const vec=x=>x?.length===3&&x.every(Number.isFinite)?Array.from(x,exact):null;
const sub=(a,b)=>a.map((v,i)=>v-b[i]),dot=(a,b)=>a.reduce((z,v,i)=>z+v*b[i],0n);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const zero=a=>a.every(x=>x===0n),sgn=x=>x>0n?1:x<0n?-1:0,sense=x=>x==='+'?1:x==='-'?-1:0;
const radFrame=(a,b)=>a&&b&&dot(a,a)===unit*unit&&dot(b,b)===unit*unit&&dot(a,b)===0n;
const U2=unit*unit;
function ratioBin(n,d,root=false){
 if(!n)return null;
 const stride=root?2:1;
 let k=Math.floor((n.toString(2).length-d.toString(2).length)/stride);
 const atLeast=j=>j>=0?n>=d<<BigInt(j*stride):(n<<BigInt(-j*stride))>=d;
 if(!atLeast(k))k--;
 return [k,k+1];
}
const gcd=(a,b)=>b?gcd(b,a%b):a;
function ratio(n,d){
 const g=gcd(n<0n?-n:n,d);
 return [String(n/g),String(d/g)];
}
function walk(N,i,kind,next,previous=null){
 const out=[];let p=0;
 for(;i;){
  const x=N.get(i);
  assert(x?.name===kind&&!out.includes(i)&&(!previous||x.values[previous]===p));
  out.push(i);p=i;i=x.values[next];
 }
 return out;
}
const same=(a,b)=>a.length===b.length&&a.every(i=>b.includes(i));
function wire(g,q){
 const N=new Map(g.nodes.map(n=>[n.index,n]));
 const named=k=>g.nodes.filter(n=>n.name===k).map(n=>n.index);
 const b=N.get(q.bodies[0]),s=N.get(b.values.shell),r=N.get(b.values.region);
 assert.deepEqual(named('BODY'),q.bodies);assert.equal(q.bodies.length,1);
 assert(b.values.body_type===2&&s?.name==='SHELL'&&r?.name==='REGION'&&r.values.type==='V'
        &&s.values.body===b.index&&s.values.region===r.index&&r.values.body===b.index&&r.values.shell===s.index
        &&!r.values.next&&!r.values.previous&&!s.values.next&&!s.values.face&&!s.values.front_face&&!s.values.vertex&&!b.values.edge);
 assert.deepEqual(named('REGION'),[r.index]);assert.deepEqual(named('SHELL'),[s.index]);
 assert.equal(named('FACE').length+named('LOOP').length,0);
 const edges=walk(N,s.values.edge,'EDGE','next','previous'),vs=walk(N,b.values.vertex,'VERTEX','next','previous');
 assert(same(edges,named('EDGE'))&&same(vs,named('VERTEX'))&&vs.length===q.verts);
 assert(same(edges,q.curves.map(x=>x[0])));
 const ownedFins=[],marks=new Map();
 for(const id of vs){
  const v=N.get(id),p=N.get(v.values.point);
  assert(v.values.owner===b.index&&p?.name==='POINT'&&p.values.owner===id&&vec(p.values.pvec));
  const fs=walk(N,v.values.fin,'FIN','next_at_vx');
  assert(fs.length>0&&fs.every(i=>N.get(i).values.vertex===id));
  marks.set(id,{p:vec(p.values.pvec),fins:fs});
  ownedFins.push(...fs);
 }
 assert(same(ownedFins,named('FIN'))&&ownedFins.length===q.fins&&new Set(ownedFins).size===ownedFins.length);
 const visits=new Set(),claims=[];
 for(const id of edges){
  const e=N.get(id),f=N.get(e.values.fin),o=N.get(f?.values.other),c=N.get(e.values.curve);
  assert(e.values.owner===s.index&&f?.name==='FIN'&&o?.name==='FIN'
         &&f.values.sense==='+'&&o.values.sense==='-'&&o.values.other===f.index&&f.values.edge===id&&o.values.edge===id
         &&[f,o].every(n=>!n.values.loop&&!n.values.forward&&!n.values.backward&&!n.values.curve&&marks.get(n.values.vertex)?.fins.includes(n.index))
         &&c?.values.owner===id&&c.name===q.curves.find(x=>x[0]===id)[1]&&(c.values.sense==='+'||c.values.sense==='-')
         &&!visits.has(f.index)&&!visits.has(o.index));
  visits.add(f.index);visits.add(o.index);
  const start=o.values.vertex,end=f.values.vertex,p0=marks.get(start).p,p1=marks.get(end).p;
  const base={edge:id,curve:c.index,sense:c.values.sense,start,end,fins:[f.index,o.index],type:c.name};
  if(c.name==='LINE'){
   const O=vec(c.values.pvec),D=vec(c.values.direction);
   assert(O&&D&&!zero(D)&&start!==end);
   const len=dot(D,D),delta=[p0,p1].map(p=>sub(p,O));
   const rawParameters=delta.map(v=>dot(v,D));
   const matches=delta.map(v=>zero(cross(v,D)));
   const directSubstitution=delta.map((v,j)=>v.every((x,i)=>x*len===rawParameters[j]*D[i]));
   assert.deepEqual(directSubstitution,matches);
   const absoluteSpan=rawParameters[1]-rawParameters[0];
   const direction=sgn(absoluteSpan)*sense(c.values.sense);
   const positive=matches.every(Boolean)&&direction===1;
   const endpointDistancePow2Metres=[p0,p1].map(p=>{const v=cross(sub(p,O),D);return ratioBin(dot(v,v),len*U2,true);});
   claims.push({...base,directionUnit:len===U2,matches,directSubstitution,direction,endpointDistancePow2Metres,
                exactSegment:positive,parameters:positive?rawParameters.map(t=>ratio(t,len)):null,
                oppositeSensePass:matches.every(Boolean)&&direction===-1});
  }else{
   assert(c.name==='CIRCLE');
   const O=vec(c.values.centre),A=vec(c.values.normal),Y=vec(c.values.x_axis),r=exact(c.values.radius);
   const frame=O&&radFrame(A,Y)&&r>0n;
   assert(O&&A&&Y&&!zero(A)&&r>0n);
   const plane=[p0,p1].map(p=>dot(sub(p,O),A)===0n);
   const planeDistancePow2Metres=[p0,p1].map(p=>{const d=dot(sub(p,O),A);return ratioBin(d*d,dot(A,A)*U2,true);});
   const matches=[p0,p1].map((p,i)=>!!(frame&&plane[i]&&dot(sub(p,O),sub(p,O))===r*r));
   const referenceSeam=matches.every(Boolean)&&start===end&&sub(p0,O).every((v,i)=>v*unit===r*Y[i]);
   const oppositeReferenceSeam=matches.every(Boolean)&&start===end&&sub(p0,O).every((v,i)=>v*unit===-r*Y[i]);
   claims.push({...base,frame:!!frame,plane,matches,planeDistancePow2Metres,
                oneVertexClosedTopology:start===end,referenceSeam,oppositeReferenceSeam,periodicSupportWithExactMarkedVertex:referenceSeam});
  }
 }
 assert(visits.size===ownedFins.length);
 const reach=new Set([vs[0]]);
 for(let i=0;i<vs.length;i++)for(const e of claims)if(reach.has(e.start)||reach.has(e.end)){reach.add(e.start);reach.add(e.end);}
 assert.equal(reach.size,vs.length);
 return {body:b.index,region:r.index,shell:s.index,edges:claims,
         localConnected:true,vertexDegrees:vs.map(i=>[i,marks.get(i).fins.length]),
         exteriorPointers:g.unresolved??[],exactLineWire:claims.every(a=>a.exactSegment===true),
         exactMarkedCircleWire:claims.length===1&&claims[0].periodicSupportWithExactMarkedVertex===true};
}
for(const [group,root,rows] of [['original',ORI,original],['net',NET,net]]){
 const scope=new Map();
 for(const q of rows)scope.set(q.h,[...(scope.get(q.h)??[]),q]);
 for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),qs=scope.get(h);
  if(!qs)continue;
  scope.delete(h);
  const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries:Z.readDirectory(raw),entries=all.filter(e=>!o||e.type===2);
  const read=e=>{
   assert(/(?:^|\/)History$|^(?:Contents\/)?Config-\d+-ResolvedFeatures$/i.test(e.name));
   if(o)return Buffer.from(o.stream(e));
   assert(e.size>=0&&e.size<=64*1024*1024);
   const b=zlib.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
   assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);
   return b;
  };
  const history=H.saved(all.map(e=>e.name),n=>read(entries.find(e=>e.name===n)));
  for(const q of qs){
   assert.equal(history.version??history.history.at(-1)?.version,q.c);
   const ent=entries[q.i],m=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.exec(ent?.name);
   assert(m);
   const b=read(ent);
   assert.equal(hash(b),q.rf);
   assert(q.a>=0&&q.end<=b.length&&b.subarray(q.a+4,q.a+4+G.length).equals(G)
          &&q.a+4+b.readUInt32LE(q.a)===q.end);
   const dec=P.sections(b.subarray(0,q.end),q.a,codec);
   assert(!dec.error&&dec.out.length===1&&dec.out[0].kind===q.kind);
   const src=Buffer.from(dec.out[0].body);
   assert.equal(src.length,q.innerLength);assert.equal(hash(src),q.inner);
   const g=X.parse(src,true);
   assert(!g.error&&g.terminated&&g.consumed===g.total);
   assert.deepEqual(g.unresolved??[],q.unresolved);
   result.push({group,h,config:Number(m[1]),slot:q.i,saveCode:q.c,frame:[q.a,q.end],streamDigest:q.rf,expandedDigest:q.inner,...wire(g,q)});
  }
 }
 assert.equal(scope.size,0);
}
assert.equal(result.length,9);
console.log(JSON.stringify(result.sort((a,b)=>a.group.localeCompare(b.group)||a.h.localeCompare(b.h)||a.frame[0]-b.frame[0])));
