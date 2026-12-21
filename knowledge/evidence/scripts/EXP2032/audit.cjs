// The nonunit normal (1,1,1) is an exact oblique tetrahedron face.
const wedgeVertices=[[0n,0n,0n],[1n,0n,0n],[0n,1n,0n],[0n,0n,1n]];
const wedgeNormal=[1n,1n,1n], wedgeOrigin=wedgeVertices[1];
const wedgeSigns=wedgeVertices.map(p=>sign(dot(wedgeNormal,subtract(p,wedgeOrigin))));
assert.deepEqual(wedgeSigns,[-1,0,0,0]);
assert.equal(sign(dot(wedgeNormal.map(x=>-x),subtract(wedgeVertices[0],wedgeOrigin))),1);
assert.equal(dot(wedgeNormal,subtract(wedgeVertices[2],wedgeOrigin)),0n);
assert.notEqual(dot(wedgeNormal,[1n,1n,0n]),0n);
function dyadicBin(n,d){
 assert(n>0n&&d>0n);
 let k=n.toString(2).length-d.toString(2).length;
 if(k<0?(n<<BigInt(-k))<d:n<(d<<BigInt(k)))k--;
 return [k,k+1];
}
const roster=JSON.parse(fs.readFileSync(process.argv[7]));
const wanted=new Map(roster.map(r=>[r.h,r])), out=[];
for(const [group,root] of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h),w=wanted.get(h);
 if(!w)continue;
 wanted.delete(h);assert(q?.sel.selected===w.config&&q.code===w.code&&q.group===group&&q.native.bodies===1);
 const A=L.archive(raw),safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
 const used=[];
 const guard={...A,names:A.names.filter(n=>safe.test(n)),read(n){assert(safe.test(n));const b=A.read(n);used.push([hash(b),b.length]);return b;}};
 let z;
 if(w.config===null){
  const m=legacy(raw);z={M:m,parsed:m.sourceParsed};
  const a=O.read(raw);
  for(const e of a.entries)if(e.type===2&&/^(?:Default|Config-[0-9]+-Body)$/.test(e.name)){
     const bytes=Buffer.from(a.stream(e));used.push([hash(bytes),bytes.length]);
  }
 }else{
  const r=L.sourceRows(guard,{ids:[w.config]},false).get(w.config);
  z=L.graphSections(r,'native');
 }
 assert(z?.M.faces.length===q.native.faces&&z.M.faces.every(f=>f.surface.type==='plane'),h);
 const g=z.parsed,N=new Map(g.nodes.map(n=>[n.index,n])),H=new Set(g.hidden??[]);
 const b=g.nodes.filter(n=>n.name==='BODY'&&!H.has(n.index));assert(b.length===1&&b[0].values.body_type===1);
 const body=b[0].index;
 const v=g.nodes.filter(n=>n.name==='VERTEX'&&n.values.owner===body),e=g.nodes.filter(n=>n.name==='EDGE'&&n.values.owner===body);
 const f=g.nodes.filter(n=>n.name==='FACE'&&[n.values.shell,n.values.front_shell].some(i=>{
  const s=N.get(i),r=N.get(s?.values.region);return s?.name==='SHELL'&&r?.name==='REGION'&&r.values.body===body;
 }));
 assert(f.length===z.M.faces.length&&v.length===z.M.vertices.size&&e.length===z.M.edges.size);
 const points=new Map(v.map(x=>[x.index,N.get(x.values.point)]));
 const fsurf=new Map(f.map(x=>[x.index,N.get(x.values.surface)]));
 const zero=a=>!a.some(Boolean),sq=a=>dot(a,a),U=exact(1), bump=(c,k)=>c[k]=(c[k]??0)+1;
 const c={}, misses=[], oblique=[], completeLine=[], sourceProof={};
 let bind=()=>{};
 if(h.startsWith('93a7b554')){
  const CM=n=>{const k=A.exact(n);return k?A.read(k).toString('base64'):null;};
  const meta=JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
    input:JSON.stringify({[h]:{code:A.code,cmgr:CM('CMgr'),header:CM('CMgrHdr2')}})}))[h];
  assert.deepEqual(L.select(A,meta),q.sel);
  const keys=A.names.filter(n=>/^(?:Contents\/)?Config-0-Partition$/i.test(n));
  assert(keys.length===1&&q.sel.selected===0);
  assert(A.names.every(n=>!/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n)));
  const stream=guard.read(keys[0]), ps=P.sections(stream,0);
  assert(!ps.error&&ps.out[0].kind==='partition');
  const xt=Buffer.from(ps.out[0].body),gg=X.parse(xt,true);
  assert(!gg.error&&gg.terminated&&gg.total===gg.consumed&&!gg.header.littleEndian);
  const ss=new Map(gg.spans.map(s=>[s.node+':'+s.label,s]));
  const nn=new Map(gg.nodes.map(n=>[n.index,n])), words=new Set;
  bind=(n,k)=>{
   const a=nn.get(n.index), s=ss.get(n.index+':'+n.name+'.'+k);
   assert(a?.name===n.name&&a.start===n.start&&s?.kind==='v'&&s.start>=a.start&&s.end<=a.end&&s.end-s.start===24);
   assert.equal(xt.readInt16BE(a.start),a.type);
   assert(n.values[k].every((v,i)=>Object.is(v,xt.readDoubleBE(s.start+8*i))));
   words.add(n.index+':'+k);
  };
  sourceProof.stream=hash(stream);sourceProof.expanded=hash(xt);
  sourceProof.configuration=q.sel;
  sourceProof.fields=()=>words.size;
 }
 for(const x of e){
  const curve=N.get(x.values.curve), a=N.get(x.values.fin), b=N.get(a?.values.other);
  if(a?.name!=='FIN'||b?.name!=='FIN'||a.values.edge!==x.index||b.values.edge!==x.index||
      b.values.other!==a.index||a.values.sense!=='+'||b.values.sense!=='-'){
    bump(c,'badFin');continue;
  }
  if(a.values.curve||b.values.curve)bump(c,'auxFinCarrier');
  if(curve?.name!=='LINE')bump(c,'notLiteralLine:'+String(curve?.name??'null'));
  const faces=[a,b].map(fin=>N.get(N.get(fin.values.loop)?.values.face));
  const PL=faces.map(face=>fsurf.get(face?.index));
  if(new Set(faces).size!==2||!PL.every(pl=>pl?.name==='PLANE')){bump(c,'badPeerPlane');continue;}
  const n=PL.map(p=>{bind(p,'normal');bind(p,'pvec');return vec(p.values.normal);});
  if(n.some(zero)){bump(c,'zeroNormal');continue;}
  if(dot(n[0],n[1])!==0n&&!zero(cross(n[0],n[1]))){bump(c,'obliqueFacePair');if(oblique.length<2)oblique.push([x.index,...faces.map(f=>f.index)]);}
  if(curve?.name==='LINE'&&curve.values.direction.filter(x=>x!==0).length>1)bump(c,'nonAxisAlignedLine');
  const pts=[a,b].map(fin=>points.get(fin.values.vertex));
  if(!pts.every(p=>p?.name==='POINT')){bump(c,'missingBoundPoint');continue;}
  const fails=[];
  if(curve?.name==='LINE'){
   bind(curve,'direction');bind(curve,'pvec');
   const D=vec(curve.values.direction),O=vec(curve.values.pvec);
   for(let j=0;j<2;j++){
    const slope=dot(n[j],D), constant=dot(n[j],subtract(O,vec(PL[j].values.pvec)));
    const status=slope?'transverse':constant?'parallelDisjoint':'inPlane';
    bump(c,'wholeLine:'+status);
    if(sourceProof.expanded&&status!=='inPlane'){
     // These signs describe the entire affine LINE, rather than just the saved segment.
     const step=dot(n[j],subtract(O.map((v,i)=>v+D[i]),vec(PL[j].values.pvec)));
     assert.equal(step-constant,slope);
     const gap=status==='parallelDisjoint'?dyadicBin(constant*constant,sq(n[j])*U*U):null;
     if(gap)assert(dot(n[j].map(v=>-v),subtract(O,vec(PL[j].values.pvec)))===-constant);
     completeLine.push([x.index,curve.index,faces[j].index,PL[j].index,status,sign(constant),sign(slope),gap]);
    }
   }
  }
  for(const p of pts){
   bind(p,'pvec');
   const X=vec(p.values.pvec);
   if(curve?.name==='LINE'){
    const D=vec(curve.values.direction), O=vec(curve.values.pvec);
    if(zero(D))bump(c,'zeroDirection');
    else if(!zero(cross(subtract(X,O),D))){bump(c,'lineEndpointMiss');fails.push([p.index,curve.index,'line']);}
   }
   for(let i=0;i<2;i++){
    if(dot(n[i],subtract(X,vec(PL[i].values.pvec)))!==0n){bump(c,'planeEndpointMiss');fails.push([p.index,PL[i].index,'plane']);}
   }
  }
  if(fails.length&&misses.length<2)misses.push([x.index,...fails]);
 }
 for(const p of fsurf.values()){
  if(p?.name!=='PLANE'){bump(c,'notLiteralPlane');continue;}
  if(sq(vec(p.values.normal))!==U*U)bump(c,'nonunitPlaneNormal');
 }
 out.push({h,code:q.code,config:w.config,previousFace:w.face,group,body,streams:used,counts:[f.length,e.length,v.length],c,misses,oblique,completeLine,...(sourceProof.expanded?{sourceProof:{...sourceProof,typedVectorFields:sourceProof.fields(),fields:undefined}}:{})});
}
assert(wanted.size===0&&out.length===57);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
