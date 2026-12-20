'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateSync,inflateRawSync}=require('node:zlib');
const [R,S,ROOT,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const q=JSON.parse(fs.readFileSync(PROOF)).find(x=>x.file.startsWith('a395b70c'));
assert(q&&q.pair.length===1);
const proof=q.pair[0],sha=b=>createHash('sha256').update(b).digest('hex');
const b8=Buffer.alloc(8),mask=(1n<<52n)-1n,scale=1n<<1074n;
function exact(x){
 b8.writeDoubleLE(x);
 const b=b8.readBigUInt64LE(),e=Number(b>>52n&2047n),m=b&mask;
 const n=e?(m|(1n<<52n))<<BigInt(e-1):m;
 return b>>63n?-n:n;
}
const vector=x=>x?.length===3&&x.every(Number.isFinite)?Array.from(x,exact):null;
const dot=(a,b)=>a.reduce((z,x,i)=>z+x*b[i],0n);
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const zero=a=>a.every(x=>x===0n),sgn=x=>x>0n?1:x<0n?-1:0,sense=x=>x==='+'?1:x==='-'?-1:0;
function residual(squared,aa,target=0n){
 const reference=target*target*aa,side=sgn(squared-reference);
 if(!side)return {side,pow2Metres:null};
 function below(e){
  const y=side>0?target+e:target-e;
  return side>0?squared<y*y*aa:y<=0n||squared>y*y*aa;
 }
 const pow=e=>exact(2**e);
 for(let e=3;e>-1074;e--)if(below(pow(e))&&!below(pow(e-1)))return {side,pow2Metres:[e-1,e]};
 return {side,pow2Metres:null};
}
function distanceToSegmentGreater(c,a,b,r){
 const A=sub(c,a),B=sub(c,b),D=sub(b,a),n=dot(D,D),u=dot(A,D);
 if(!n||u<=0n)return dot(A,A)>r*r;
 if(u>=n)return dot(B,B)>r*r;
 const v=cross(A,D);
 return dot(v,v)>r*r*n;
}
const orient=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const ordered=(a,b,x)=>(a<=x&&x<=b)||(b<=x&&x<=a);
const contains=(a,b,c)=>orient(a,b,c)===0n&&ordered(a[0],b[0],c[0])&&ordered(a[1],b[1],c[1]);
function segmentsSeparated(a,b,c,d){
 const u=sgn(orient(a,b,c)),v=sgn(orient(a,b,d)),m=sgn(orient(c,d,a)),n=sgn(orient(c,d,b));
 return !(u*v<0&&m*n<0||contains(a,b,c)||contains(a,b,d)||contains(c,d,a)||contains(c,d,b));
}
const files=fs.readdirSync(ROOT,{recursive:true}).filter(f=>/\.sldprt$/i.test(f)&&!f.split(path.sep).includes('not-a-part')).sort();
let result=null;
for(const f of files){
 const raw=fs.readFileSync(path.join(ROOT,f));
 if(sha(raw)!==q.file)continue;
 const A=L.archive(raw),part=A.exact('Config-'+q.config+'-Partition')??(q.config===0?A.exact('Partition'):null);
 assert(part);
 const sections=P.sections(A.read(part),0,{inflate:inflateSync,inflateRaw:inflateRawSync});assert(!sections.error);
 const section=sections.out.findIndex(s=>s.kind==='partition'),bytes=Buffer.from(sections.out[section].body),g=X.parse(bytes,true);
 assert(!g.error&&g.terminated&&g.consumed===g.total&&proof.state==='base'&&proof.section===section);
 assert.equal(L.bodies(g).find(x=>x.ptr===proof.body)?.member,1);
 const N=new Map(g.nodes.map(n=>[n.index,n]));
 const face=N.get(proof.supports[1].face),otherFace=N.get(proof.supports[0].face);
 const shared=N.get(proof.edge),sf=N.get(proof.fin[1]),loop=N.get(sf.values.loop);
 assert(face.name==='FACE'&&otherFace.name==='FACE'&&sf.values.edge===shared.index&&loop.values.face===face.index);
 const faceOwn=f=>(N.get(f.values.shell)??N.get(f.values.front_shell)).values.body;
 assert.equal(faceOwn(face),proof.body);assert.equal(faceOwn(otherFace),proof.body);
 const P1=N.get(face.values.surface),P2=N.get(otherFace.values.surface);
 assert.equal(P1.name,'PLANE');assert.equal(P2.name,'PLANE');
 const O=vector(P1.values.pvec),B=vector(P1.values.normal),P0=vector(P2.values.pvec),A0=vector(P2.values.normal);
 assert(O&&B&&P0&&A0&&!zero(B)&&!zero(A0));
 const owner=new Set();let i=face.values.loop;
 for(;i;){
  const u=N.get(i);assert(u?.name==='LOOP'&&u.values.face===face.index&&!owner.has(i));owner.add(i);i=u.values.next;
 }
 assert(owner.has(loop.index));
 const start=loop.values.fin,seen=new Set(),rows=[],geometry=[];i=start;
 for(;i;){
  const f=N.get(i),op=N.get(f.values.other),e=N.get(f.values.edge),c=N.get(e.values.curve);
  const previous=N.get(f.values.backward),next=N.get(f.values.forward);
  assert(f?.name==='FIN'&&f.values.loop===loop.index&&!seen.has(i)&&previous?.values.forward===i&&next?.values.backward===i);
  assert(op?.name==='FIN'&&op.values.other===f.index&&op.values.edge===e.index&&sense(op.values.sense)*sense(f.values.sense)===-1);
  assert(e?.name==='EDGE'&&e.values.owner===proof.body&&e.values.fin===(f.values.sense==='+'?f.index:op.index));
  assert(!f.values.curve&&!op.values.curve);
  const u=N.get(op.values.vertex),v=N.get(f.values.vertex);
  assert(u?.name==='VERTEX'&&v?.name==='VERTEX'&&u.values.owner===proof.body&&v.values.owner===proof.body&&previous.values.vertex===u.index&&u.index!==v.index);
  const points=[u,v].map(x=>{const p=N.get(x.values.point);assert(p?.name==='POINT');return vector(p.values.pvec);});
  assert(points.every(Boolean));
  const endpointSide=points.map(x=>sgn(dot(A0,sub(x,P0))));
  const row={edge:e.index,fin:f.index,curve:c.index,type:c.name,curveSense:c.values.sense,finSense:f.values.sense,
             vertices:[u.index,v.index],endpointSide,endpointOnFace:points.map(x=>dot(B,sub(x,O))===0n)};
  if(c.name==='LINE'){
   const Y=vector(c.values.pvec),D=vector(c.values.direction);
   assert(Y&&D&&!zero(D));
   row.carrierOnFace=dot(B,sub(Y,O))===0n&&dot(B,D)===0n;
   row.offset=points.map(x=>{const k=cross(sub(x,Y),D);return residual(dot(k,k),dot(D,D));});
   row.endpointOnCurve=row.offset.map(x=>x.side===0);
   geometry.push({edge:e.index,type:'LINE',points});
   row.orientedSign=sgn(dot(D,sub(points[1],points[0])))*sense(c.values.sense)*sense(f.values.sense);
  }else{
   assert.equal(c.name,'CIRCLE');
   const C=vector(c.values.centre),A=vector(c.values.normal),H=vector(c.values.x_axis),r=exact(c.values.radius);
   assert(C&&A&&H&&r>0n&&!zero(A)&&!zero(H));
   row.frame=[dot(A,A)===scale*scale,dot(H,H)===scale*scale,dot(A,H)===0n];
   row.carrierOnFace=zero(cross(A,B))&&dot(B,sub(C,O))===0n;
   const V=points.map(x=>sub(x,C)),AA=dot(A,A);
   row.offset=V.map(x=>{const h=dot(A,x),k=cross(x,A);return {axial:residual(h*h,AA),radial:residual(dot(k,k),AA,r)};});
   row.endpointOnCurve=row.offset.map(x=>!x.axial.side&&!x.radial.side);
   const side=dot(A0,sub(C,P0)),z=dot(A0,A),spread=r*r*(dot(A0,A0)*AA-z*z);
   const delta=side*side*AA-spread;
   row.fullLocusOtherPlane={centreSide:sgn(side),distanceVsExtent:sgn(delta),gap:z===0n?residual(side*side,dot(A0,A0),r):null};
   geometry.push({edge:e.index,type:'CIRCLE',C,r});
   const turn=sgn(dot(A,cross(V[0],V[1])))*sense(c.values.sense)*sense(f.values.sense);
   row.radialDeterminantSign=turn;
   row.sweep=row.frame.every(Boolean)&&row.endpointOnCurve.every(Boolean)
       ?turn>0?'less than half turn, without additional winding':turn<0?'more than half turn, without additional winding'
         :dot(V[0],V[1])<0n?'half turn, without additional winding':'coincident radial endpoints'
       :null;
  }
  rows.push(row);seen.add(i);i=f.values.forward;if(i===start)break;
 }
 assert(i===start&&rows.length===8&&rows.filter(x=>x.type==='CIRCLE').length===4);
 const normalAxis=B.findIndex(x=>x!==0n),axes=[(normalAxis+1)%3,(normalAxis+2)%3];
 const nonadjacent=[];
 for(let a=0;a<geometry.length;a++)for(let b=a+2;b<geometry.length;b++){
  if(a===0&&b===geometry.length-1)continue;
  const u=geometry[a],v=geometry[b];let separated=false;
  if(u.type==='LINE'&&v.type==='LINE'){
   const xy=p=>axes.map(i=>p[i]);
   separated=segmentsSeparated(...u.points.map(xy),...v.points.map(xy));
  }else if(u.type==='CIRCLE'&&v.type==='CIRCLE'){
   const d=sub(u.C,v.C);separated=dot(d,d)>(u.r+v.r)**2n;
  }else{
   const [l,c]=u.type==='LINE'?[u,v]:[v,u];
   separated=distanceToSegmentGreater(c.C,...l.points,c.r);
  }
  nonadjacent.push({edgePair:[u.edge,v.edge],typePair:[u.type,v.type],separated});
 }
 const untouched=rows.every(x=>x.carrierOnFace&&x.endpointOnFace.every(Boolean)&&x.endpointOnCurve.every(Boolean));
 result={file:q.file,config:q.config,save:q.code,edge:proof.edge,face:face.index,other:otherFace.index,loop:loop.index,
         loops:owner.size,primaryDigest:sha(bytes),row:rows,nonadjacent,exactClosedBoundaryPossible:untouched};
 break;
}
assert(result);
console.log(JSON.stringify(result));
