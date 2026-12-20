const ws=[];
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
function bracket(n,e){
 if(!n)return null;
 const z=n>0n?n:-n;
 let k=z.toString(2).length-1-e;
 return [k,k+1];
}
function walk(N,i,kind,next,previous=null){
 const seen=new Set();let p=0;
 for(;i;){
  const x=N.get(i);
  if(x?.name!==kind||seen.has(i)||(previous&&x.values[previous]!==p))return null;
  seen.add(i);p=i;i=x.values[next];
 }
 return [...seen];
}
function sheet(N,B,visible){
 const fail=(why,detail)=>({exact:false,why,detail});
 const r=N.get(B.values.region),s=N.get(B.values.shell),f=N.get(s?.values.face),c=N.get(f?.values.surface);
 if(r?.name!=='REGION'||r.values.type!=='V'||r.values.body!==B.index||r.values.next||r.values.previous||
    s?.name!=='SHELL'||s.values.body!==B.index||s.values.region!==r.index||r.values.shell!==s.index||
    s.values.next||s.values.edge||s.values.vertex||!f||s.values.front_face!==f.index||
    f.values.shell!==s.index||f.values.front_shell!==s.index||f.values.next||f.values.previous||f.values.next_front||f.values.previous_front)
    return fail('not one open sheet shell with a shared front/back face');
 const regional=[...N.values()].filter(x=>x.name==='REGION'&&x.values.body===B.index);
 const shells=[...N.values()].filter(x=>x.name==='SHELL'&&x.values.body===B.index);
 const rawFaces=[...N.values()].filter(x=>x.name==='FACE'&&(x.values.shell===s.index||x.values.front_shell===s.index));
 if(regional.length!==1||shells.length!==1||rawFaces.length!==1||!visible.includes(f.index))
    return fail('selected sheet face inventory differs',{regions:regional.length,shells:shells.length,rawFaces:rawFaces.map(x=>x.index),visible,rawFace:f.index});
 const edges=walk(N,B.values.edge,'EDGE','next','previous'),vertices=walk(N,B.values.vertex,'VERTEX','next','previous');
 const ownedEdges=[...N.values()].filter(x=>x.name==='EDGE'&&x.values.owner===B.index);
 const ownedVertices=[...N.values()].filter(x=>x.name==='VERTEX'&&x.values.owner===B.index);
 if(!edges||edges.length!==2||ownedEdges.length!==2||!edges.every(x=>ownedEdges.some(y=>x===y.index))
    ||!vertices||vertices.length||ownedVertices.length)return fail('not the complete two-edge vertexless sheet');
 const loops=walk(N,f.values.loop,'LOOP','next');
 if(!loops||loops.length!==2||c?.name!=='CYLINDER')return fail('not two loops on one literal cylinder');
 const C=vec(c.values.pvec),A=vec(c.values.axis),X=vec(c.values.x_axis),R=exact(c.values.radius);
 if(!C||!radFrame(A,X)||R<=0n)return fail('literal cylinder frame or radius refused');
 const direction=sense(f.values.sense)*sense(c.values.sense);
 if(!direction)return fail('cylinder face direction refused');
 const rows=[],controlledFins=[];
 for(const lid of loops){
  const l=N.get(lid),u=N.get(l.values.fin),v=N.get(u?.values.other),e=N.get(u?.values.edge),cc=N.get(e?.values.curve);
  if(l.values.face!==f.index||u?.name!=='FIN'||v?.name!=='FIN'||u.values.loop!==lid||u.values.forward!==u.index||u.values.backward!==u.index
     ||v.values.loop||v.values.forward||v.values.backward||v.values.other!==u.index||v.values.edge!==e?.index
     ||sense(u.values.sense)*sense(v.values.sense)!==-1||e?.name!=='EDGE'||e.values.fin!==(u.values.sense==='+'?u.index:v.index)
     ||u.values.vertex||v.values.vertex||u.values.curve||v.values.curve||!edges.includes(e.index)||cc?.name!=='CIRCLE')
   return fail('unproved direct ring FIN or unlooped mate',lid);
  const O=vec(cc.values.centre),N0=vec(cc.values.normal),X0=vec(cc.values.x_axis),r0=exact(cc.values.radius);
  const frame=O&&radFrame(N0,X0)&&r0>0n;
  const axis=frame&&zero(cross(A,N0))&&zero(cross(sub(O,C),A));
  const radiusExact=r0===R;
  rows.push({loop:lid,edge:e.index,curve:cc.index,fin:u.index,opposed:v.index,frame,axis,radiusExact,perturbedRadiusExact:r0===R+(unit>>20n),
             radiusSide:sgn(r0-R),radiusGapPow2Metres:bracket(r0-R,1074),
             winding:frame?sgn(dot(A,N0))*sense(cc.values.sense)*sense(u.values.sense):0,
             axial:O?dot(sub(O,C),A):null});
  controlledFins.push(u.index,v.index);
 }
 if(new Set(rows.map(r=>r.edge)).size!==edges.length||new Set(controlledFins).size!==4||
    [...N.values()].some(n=>n.name==='FIN'&&edges.includes(n.values.edge)&&!controlledFins.includes(n.index)))
     return fail('not the complete direct boundary FIN inventory');
 rows.sort((a,b)=>a.axial<b.axial?-1:a.axial>b.axial?1:0);
 const thickness=rows[0].axial===null||rows[1].axial===null?0n:rows[1].axial-rows[0].axial;
 const windingFits=rows[0].winding===direction&&rows[1].winding===-direction;
 const boundary=rows.map(({axial,...z})=>({...z,axialOrder:axial===rows[0].axial?'lower':'upper'}));
 const exactFit=thickness>0n&&windingFits&&rows.every(f=>f.frame&&f.axis&&f.radiusExact);
 const gcd=(a,b)=>b?gcd(b,a%b):a;
 const frac=(n,d)=>{const g=gcd(n<0n?-n:n,d);return [String(n/g),String(d/g)];};
 return {exact:exactFit,why:exactFit?null:'literal frame, radius, axial range or boundary sense failed',
         region:r.index,shell:s.index,face:f.index,cylinder:c.index,direction,boundary,
         radiusExactMetres:frac(R,unit),thicknessExactMetres:frac(thickness,unit*unit),
         axialEndsExactMetres:rows.every(x=>x.axial!==null)?rows.map(x=>frac(x.axial,unit*unit)):null,
         windingFits,reversedBoundaryControl:rows[0].winding===-direction&&rows[1].winding===direction,
         radiusPerturbationControl:rows.some(x=>x.perturbedRadiusExact)};
}
for(const [group,root] of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;
 proof.delete(h);
 const graph0=graph(raw,q),P0=graph0.sourceParsed,N=new Map(P0.nodes.map(n=>[n.index,n])),hidden=new Set(P0.hidden??[]);
 for(const id of [2,82]){
  const B=N.get(id);
  assert(B?.name==='BODY'&&B.values.body_type===3&&!hidden.has(id)&&L.bodies({nodes:P0.nodes}).find(x=>x.ptr===id)?.member===1);
  const selected=graph0.faces.filter(f=>f.body===id);
  assert.equal(selected.length,1);
  const [f]=selected;
  const own=P0.nodes.filter(x=>x.name==='FACE'&&(x.values.section_node_id??x.values.node_id)===f.displayId
              &&[x.values.shell,x.values.front_shell].some(k=>N.get(k)?.values.body===id));
  assert.equal(own.length,1);
  const [r]=own;
  ws.push({h,config:q.sel.selected,code:q.code,body:id,kind:'open cylindrical sheet',
           faceIdentity:{rawFace:r.index,rawNodeId:r.values.node_id,sectionNodeId:r.values.section_node_id??null,
                         selectedGraphId:f.id,selectedDisplayId:f.displayId,uniqueSameBody:true},...sheet(N,B,[r.index])});
 }
}
assert(proof.size===0&&ws.length===2);
console.log(JSON.stringify(ws));
