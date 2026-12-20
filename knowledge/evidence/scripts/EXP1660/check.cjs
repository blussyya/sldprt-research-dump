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
function walk(N,i,kind,next,previous=null){
 const seen=new Set();let p=0;
 for(;i;){
  const x=N.get(i);
  if(x?.name!==kind||seen.has(i)||(previous&&x.values[previous]!==p))return null;
  seen.add(i);p=i;i=x.values[next];
 }
 return [...seen];
}
const scope=JSON.parse(fs.readFileSync(process.argv[7]));
const targets=new Map();
for(const q of scope) targets.set(q.h,[...(targets.get(q.h)??[]),q]);
const out=[];
const U2=unit*unit;
const equal=(a,b)=>a.every((x,i)=>x===b[i]);
const unitVector=a=>a&&dot(a,a)===U2;
function ratioBin(n,d,root=false){
 if(!n)return null;
 const stride=root?2:1;
 let k=Math.floor((n.toString(2).length-d.toString(2).length)/stride);
 const atLeast=j=>j>=0?n>=d<<BigInt(j*stride):(n<<BigInt(-j*stride))>=d;
 if(!atLeast(k))k--;
 return [k,k+1];
}
function signedRadiusBounds(Q,R){
 const side=sgn(Q-R*R);
 if(!side)return {side,powerOfTwoMetres:null};
 function atLeast(k){
  const D=1n<<BigInt(k+1074),M=R+BigInt(side)*D;
  return side>0?Q>=M*M:M>=0n&&Q<=M*M;
 }
 let lo=-1074,hi=1024;
 if(!atLeast(lo))return {side,powerOfTwoMetres:null,belowSmallestBinary64Metres:true};
 while(hi-lo>1){
  const m=Math.floor((lo+hi)/2);
  if(atLeast(m))lo=m;else hi=m;
 }
 return {side,powerOfTwoMetres:[lo,hi]};
}
function check(N,B,f){
 const r=N.get(B.values.region),s=N.get(B.values.shell),c=N.get(f.values.surface),l=N.get(f.values.loop);
 const select=(name,p)=>[...N.values()].filter(n=>n.name===name&&p(n.values)).map(n=>n.index);
 const match=(x,y)=>x&&x.length===y.length&&x.every(k=>y.includes(k));
 assert(r?.name==='REGION'&&r.values.type==='V'&&r.values.body===B.index&&!r.values.next&&!r.values.previous
        &&s?.name==='SHELL'&&s.values.body===B.index&&r.values.shell===s.index&&s.values.region===r.index
        &&!s.values.next&&!s.values.edge&&!s.values.vertex&&s.values.face===f.index&&s.values.front_face===f.index
        &&f.values.shell===s.index&&f.values.front_shell===s.index&&!f.values.next&&!f.values.previous&&!f.values.next_front&&!f.values.previous_front
        &&match(select('REGION',x=>x.body===B.index),[r.index])&&match(select('SHELL',x=>x.body===B.index),[s.index])
        &&match(select('FACE',x=>x.shell===s.index||x.front_shell===s.index),[f.index])
        &&l?.name==='LOOP'&&l.values.face===f.index&&!l.values.next&&c?.name==='CONE');
 const C=vec(c.values.pvec),A=vec(c.values.axis),X=vec(c.values.x_axis),R=exact(c.values.radius);
 const frame=!!(C&&radFrame(A,X)&&R>=0n);
 const S0=exact(c.values.sin_half_angle),C0=exact(c.values.cos_half_angle);
 assert(C0>0n);
 const orientation=sense(f.values.sense)*sense(c.values.sense);
 const edgeIds=walk(N,B.values.edge,'EDGE','next','previous');
 const vertexIds=walk(N,B.values.vertex,'VERTEX','next','previous');
 assert([3,4].includes(edgeIds?.length)&&vertexIds?.length===edgeIds.length&&match(edgeIds,select('EDGE',x=>x.owner===B.index))
        &&match(vertexIds,select('VERTEX',x=>x.owner===B.index)));
 const arcs=[],verts=new Map(),ids=new Set();
 for(let i=l.values.fin;!ids.has(i);){
  assert(arcs.length<edgeIds.length&&N.has(i));
  const u=N.get(i),v=N.get(u.values.other),e=N.get(u.values.edge),k=N.get(e?.values.curve);
  assert(u.name==='FIN'&&v?.name==='FIN'&&u.values.loop===l.index&&N.get(u.values.forward)?.values.backward===i
         &&N.get(u.values.backward)?.values.forward===i&&!v.values.loop&&!v.values.forward&&!v.values.backward
         &&v.values.other===i&&v.values.edge===e.index&&sense(u.values.sense)*sense(v.values.sense)===-1
         &&!u.values.curve&&!v.values.curve&&edgeIds.includes(e.index)&&e.values.fin===(sense(u.values.sense)>0?i:v.index)
         &&k?.values.owner===e.index&&['LINE','CIRCLE'].includes(k.name)
         &&vertexIds.includes(u.values.vertex)&&vertexIds.includes(v.values.vertex)
         &&N.get(u.values.backward)?.values.vertex===v.values.vertex);
  ids.add(i);ids.add(v.index);
  const points=[v,u].map(a=>{
   const n=N.get(a.values.vertex),p=N.get(n.values.point);
   assert(p?.name==='POINT'&&p.values.owner===n.index&&vec(p.values.pvec));
   const P=vec(p.values.pvec);verts.set(n.index,P);return P;
  });
  const a={edge:e.index,fin:i,opposed:v.index,curve:k.index,start:v.values.vertex,end:u.values.vertex,kind:k.name};
  if(k.name==='LINE'){
   const O=vec(k.values.pvec),D=vec(k.values.direction);
   assert(O&&D&&!zero(D));
   const W=sub(O,C),CW=cross(W,A),CD=cross(D,A);
   a.lineDirectionUnit=unitVector(D);
   a.lineDirectionNormSign=sgn(dot(D,D)-U2);
   a.endpointLineDistancePow2Metres=points.map(P=>{const v=cross(sub(P,O),D);return ratioBin(dot(v,v),dot(D,D)*U2,true);});
   a.directionScaleControl=points.every(P=>{const v=cross(sub(P,O),D);const scaled=cross(sub(P,O),D.map(x=>2n*x));return dot(scaled,scaled)===4n*dot(v,v);});
   a.endpointsExact=points.map(P=>zero(cross(sub(P,O),D)));
   a.finiteDirection=sgn(dot(sub(points[1],points[0]),D))*sense(k.values.sense)*sense(u.values.sense);
   a.variants=frame?[1n,-1n].map(sign=>{
    const M=R*C0*unit+sign*dot(W,A)*S0,N1=sign*dot(D,A)*S0;
    const q=[dot(CW,CW)*C0*C0-M*M,2n*(dot(CW,CD)*C0*C0-M*N1),dot(CD,CD)*C0*C0-N1*N1];
    const endR=points.map(P=>R*C0*unit+sign*dot(sub(P,C),A)*S0);
    return {coefficientSigns:q.map(sgn),wholeSupport:frame&&q.every(x=>x===0n),
            finiteRadiusSigns:endR.map(sgn)};
   }):[null,null];
  }else{
   const O=vec(k.values.centre),D=vec(k.values.normal),Y=vec(k.values.x_axis),r0=exact(k.values.radius);
   const cf=!!(O&&radFrame(D,Y)&&r0>0n);
   const coax=!!(O&&D&&zero(cross(A,D))&&zero(cross(sub(O,C),A)));
   a.circleFrame=cf;
   a.circleNormalNormSign=D?sgn(dot(D,D)-U2):null;
   a.circleReferenceNormSign=Y?sgn(dot(Y,Y)-U2):null;
   a.circleOrthogonalitySign=D&&Y?sgn(dot(D,Y)):null;
   a.coaxial=coax;
   a.endpointsInCirclePlane=cf?points.map(P=>dot(sub(P,O),D)===0n):[false,false];
   a.endpointsExact=cf?points.map(P=>{const d=sub(P,O);return dot(d,D)===0n&&dot(d,d)===r0*r0;}):[false,false];
   a.endpointRadius=cf?points.map(P=>signedRadiusBounds(dot(sub(P,O),sub(P,O)),r0)):null;
   a.angularDirection=frame&&cf?sgn(dot(A,D))*sense(k.values.sense)*sense(u.values.sense):0;
   a.variants=frame?[1n,-1n].map(sign=>{
    const n=R*C0*unit+sign*dot(sub(O,C),A)*S0,m=r0*C0*unit;
    return {radiusSign:sgn(n),deltaSign:sgn(m-n),wholeSupport:frame&&cf&&coax&&n===m,
            radialGapPow2Metres:ratioBin(m>=n?m-n:n-m,C0*unit*unit)};
   }):[null,null];
  }
  arcs.push(a);
  i=u.values.forward;
  if(ids.has(i))assert(i===l.values.fin);
 }
 assert(arcs.length===edgeIds.length&&new Set(arcs.map(z=>z.edge)).size===edgeIds.length&&verts.size===vertexIds.length
        &&match(select('FIN',x=>edgeIds.includes(x.edge)),[...ids]));
 const lines=arcs.filter(x=>x.kind==='LINE'),circles=arcs.filter(x=>x.kind==='CIRCLE');
 assert(lines.length===2&&circles.length===arcs.length-2);
 const closures=[0,1].map(k=>arcs.every(a=>a.variants[k]?.wholeSupport&&a.endpointsExact.every(Boolean)
        &&(a.kind==='CIRCLE'||(a.finiteDirection===1&&a.variants[k].finiteRadiusSigns.every(v=>v>=0)))));
 return {frame,anglePairUnit:S0*S0+C0*C0===U2,axisNormSign:sgn(dot(A,A)-U2),referenceNormSign:sgn(dot(X,X)-U2),
         frameOrthogonalitySign:sgn(dot(A,X)),anglePairNormSign:sgn(S0*S0+C0*C0-U2),savedSineSign:sgn(S0),
         region:r.index,shell:s.index,face:f.index,cone:c.index,loop:l.index,orientation,
         sense:{face:f.values.sense,cone:c.values.sense},necessaryClosureBySign:closures,edges:arcs};

}
for(const p of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(p)||p.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(ORI,p)),h=hash(raw),t=targets.get(h);
 if(!t)continue;
 targets.delete(h);
 const q=proof.get(h),g=graph(raw,q),P=g.sourceParsed,N=new Map(P.nodes.map(x=>[x.index,x])),hidden=new Set(P.hidden??[]);
 for(const row of t){
  const B=N.get(row.body);
  assert(B?.name==='BODY'&&B.values.body_type===3&&!hidden.has(B.index)&&L.bodies({nodes:P.nodes}).find(x=>x.ptr===B.index)?.member===1);
  const own=g.faces.filter(f=>f.body===B.index);
  assert.equal(own.length,1);
  const exactFaces=P.nodes.filter(x=>x.name==='FACE'&&(x.values.section_node_id??x.values.node_id)===own[0].displayId
               &&[x.values.shell,x.values.front_shell].some(i=>N.get(i)?.values.body===B.index));
  assert.equal(exactFaces.length,1);assert.equal(exactFaces[0].index,row.faces[0].face);
  out.push({h,config:q.sel.selected,code:q.code,body:B.index,...check(N,B,exactFaces[0])});
 }
}
assert(!targets.size&&out.length===10);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.body-b.body)));
