const {membership:q,frames,prior}=JSON.parse(fs.readFileSync(MAN));
const U=exact(1),zero=x=>!x.some(Boolean);
const strictBoxContain=(a,b)=>[0,1,2].every(k=>a.lo[k]<b.lo[k]&&b.hi[k]<a.hi[k]);
const disjoint=(a,b)=>[0,1,2].find(k=>a.hi[k]<b.lo[k]||b.hi[k]<a.lo[k]);
const key=x=>x.join(',');
function chamber(g,N,x,b,offset){
 const spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const ids=g.spans.filter(s=>s.label==='node_index');
 assert(ids.length===g.nodes.length);
 const ni=new Map(g.nodes.map((n,i)=>[n.index,ids[i]]));
 const body=N.get(b.ptr), tally={rawPointers:0,rawVectors:0,rawChars:0};
 const setSame=(a,b)=>eq([...new Set(a)].sort((x,y)=>x-y),[...new Set(b)].sort((x,y)=>x-y))&&a.length===b.length;
 function at(n,f,k,w){
  const s=spans.get(n.index+':'+n.name+'.'+f),i=ni.get(n.index);
  assert(s?.kind===k&&s.start>=n.start&&s.end<=n.end&&x.readInt16BE(n.start)===n.type&&unpack(i.start,i.end)===n.index&&(!w||s.end-s.start===w),n.name+'.'+f);
  return s;
 }
 function unpack(a,z){const v=x.readInt16BE(a);if(v>0){assert(z-a===2);return v-1;}
   const t=x.readInt16BE(a+2);assert(v<0&&z-a===4&&t>0);return t*32767-v-1;}
 function ptr(n,f){const s=at(n,f,'p'),v=unpack(s.start,s.end);assert.equal(v,n.values[f]);tally.rawPointers++;return v;}
 function typed(n,f,k){const a=N.get(ptr(n,f));assert.equal(a?.name,k);return a;}
 function no(n,...keys){for(const k of keys)assert.equal(ptr(n,k),0);}
 function char(n,k){const v=String.fromCharCode(x[at(n,k,'c',1).start]);assert.equal(v,n.values[k]);tally.rawChars++;return v;}
 function v(n,k){const s=at(n,k,'v',24);tally.rawVectors++;
  return n.values[k].map((v,i)=>{assert(Number.isFinite(v)&&Object.is(v,x.readDoubleBE(s.start+8*i))&&x.readBigUInt64BE(s.start+8*i)!==0xc2bc928f996e0000n);return exact(v);});}
 function walk(first,k,next,previous,guard){
  const a=[],s=new Set;
  for(let i=first,last=0;i;){
   const n=N.get(i);assert(n?.name===k&&!s.has(i)&&guard(n));
   if(previous)assert.equal(ptr(n,previous),last);
   s.add(i);a.push(n);last=i;i=ptr(n,next);
  }
  return a;
 }
 const regions=walk(ptr(body,'region'),'REGION','next','previous',r=>ptr(r,'body')===body.index);
 assert.equal(regions.length,4);
 const solid=regions.filter(r=>char(r,'type')==='S'), voids=regions.filter(r=>char(r,'type')==='V');
 assert(solid.length===1&&voids.length===3);
 const back=walk(ptr(solid[0],'shell'),'SHELL','next',null,s=>ptr(s,'region')===solid[0].index);
 assert(back.length===3&&ptr(body,'shell')===back[0].index);
 const front=voids.map(r=>{const s=typed(r,'shell','SHELL');assert.equal(ptr(s,'region'),r.index);no(s,'next');return s;});
 assert(setSame([...back,...front].map(s=>s.index),g.nodes.filter(s=>s.type===13).map(s=>s.index)));
 const es=walk(ptr(body,'edge'),'EDGE','next','previous',e=>ptr(e,'owner')===body.index);
 const vs=walk(ptr(body,'vertex'),'VERTEX','next','previous',p=>ptr(p,'owner')===body.index);
 assert(es.length===36&&vs.length===24);
 const rosters={faces:new Set,edges:new Set,vertices:new Set,fins:new Set,loops:new Set};
 const all=(name,set)=>setSame(g.nodes.filter(n=>n.name===name).map(n=>n.index),[...set]);
 const boxes=[];
 for(const s of back){
  no(s,'front_face','edge','vertex');
  assert(ptr(s,'body')===body.index);
  const f=walk(ptr(s,'face'),'FACE','next','previous',n=>ptr(n,'shell')===s.index);
  assert(f.length===6);
  const j=front.find(y=>y.index===ptr(f[0],'front_shell'));
  assert(j&&f.every(y=>ptr(y,'front_shell')===j.index));
  assert([0,body.index].includes(ptr(j,'body')));no(j,'face','edge','vertex');
  const ff=walk(ptr(j,'front_face'),'FACE','next_front','previous_front',n=>ptr(n,'front_shell')===j.index);
  assert(setSame(f.map(z=>z.index),ff.map(z=>z.index)));
  const points=new Map, UQ=new Map, typedFaces=[], edgeUses=new Map;
  for(const face of f){
   assert(!rosters.faces.has(face.index));rosters.faces.add(face.index);
   const P=typed(face,'surface','PLANE'), loop=typed(face,'loop','LOOP');
   assert(ptr(P,'owner')===face.index&&ptr(loop,'face')===face.index);
   no(loop,'next');assert(!rosters.loops.has(loop.index));rosters.loops.add(loop.index);
   const norm=v(P,'normal'),O=v(P,'pvec'),X=v(P,'x_axis'),k=norm.findIndex(x=>x!==0n);
   assert(k>=0&&norm.filter(x=>x!==0n).length===1&&dot(norm,X)===0n&&!zero(X));
   const signFace=sense(char(P,'sense'))*sense(char(face,'sense')), nSign=sign(norm[k])*signFace;
   const loopStart=ptr(loop,'fin'),seen=new Set(),finEdges=[], coords=[];
   for(let i=loopStart;i!==0&&!seen.has(i);){
    const t=N.get(i);assert(t?.type===17&&ptr(t,'loop')===loop.index&&!rosters.fins.has(i));
    seen.add(i);rosters.fins.add(i);
    const e=typed(t,'edge','EDGE'), l=typed(e,'curve','LINE'), a=typed(t,'other','FIN');
    assert(ptr(l,'owner')===e.index&&ptr(e,'owner')===body.index&&ptr(a,'other')===i&&ptr(a,'edge')===e.index);
    no(t,'curve');no(a,'curve');
    const tsg=sense(char(t,'sense'));assert(sense(char(a,'sense'))===-tsg&&ptr(e,'fin')===(tsg===1?t.index:a.index));
    const L=v(l,'pvec'),D=v(l,'direction');assert(!zero(D));
    const ep=[a,t].map(fin=>{
     const V=typed(fin,'vertex','VERTEX'), pt=typed(V,'point','POINT');assert(ptr(V,'owner')===body.index&&ptr(pt,'owner')===V.index);
     const C=v(pt,'pvec');assert(dot(norm,subtract(C,O))===0n&&zero(cross(subtract(C,L),D)));
     if(points.has(V.index))assert(eq(points.get(V.index),C));else points.set(V.index,C);
     return [V.index,C];
    });
    const ch=subtract(ep[1][1],ep[0][1]);
    assert(ch.filter(x=>x!==0n).length===1&&sign(dot(ch,D))===tsg*sense(char(l,'sense')));
    finEdges.push([e.index,ep[0][0],ep[1][0],tsg]);coords.push(ep[0][1]);
    const fwd=typed(t,'forward','FIN');assert(ptr(fwd,'backward')===i);i=fwd.index;
    const uses=edgeUses.get(e.index)??[];uses.push([face.index,tsg]);edgeUses.set(e.index,uses);
    if(i===loopStart)break;
   }
   assert(seen.size===4&&coords.length===4&&ptr(N.get([...seen].at(-1)),'forward')===loopStart);
   assert(finEdges.every((r,j)=>r[2]===finEdges[(j+1)%4][1]));
   const signArea=sign(coords.reduce((a,p,i)=>a+cross(p,coords[(i+1)%4])[k],0n));
   assert(signArea===nSign);
   assert(new Set(coords.map(key)).size===4);
   const vals=coords.map(v=>v[k]);assert(vals.every(z=>z===O[k]));
   typedFaces.push({id:face.index,axis:k,level:O[k],nSign,finEdges});
  }
  assert(points.size===8&&edgeUses.size===12);
  for(const [eid,uses]of edgeUses){assert(uses.length===2&&uses[0][0]!==uses[1][0]&&uses[0][1]===-uses[1][1]&&!rosters.edges.has(eid));rosters.edges.add(eid);}
  for(const [pid,C]of points){assert(!rosters.vertices.has(pid)&&!UQ.has(key(C)));rosters.vertices.add(pid);UQ.set(key(C),pid);}
  const bounds=[0,1,2].map(k=>[...new Set([...points.values()].map(C=>C[k]))].sort((a,b)=>sign(a-b)));
  assert(bounds.every(r=>r.length===2&&r[0]<r[1]));
  for(const a of bounds[0])for(const b of bounds[1])for(const c of bounds[2])assert(UQ.has(key([a,b,c])));
  const lo=bounds.map(x=>x[0]),hi=bounds.map(x=>x[1]), extent=subtract(hi,lo);
  const orientation=[];
  for(let k=0;k<3;k++){
   const z=typedFaces.filter(r=>r.axis===k);assert(z.length===2);
   const a=z.find(r=>r.level===lo[k]), b=z.find(r=>r.level===hi[k]);assert(a&&b&&a.nSign===-b.nSign);
   for(const face of z)assert(face.finEdges.every(e=>points.get(e[1])[k]===face.level&&points.get(e[2])[k]===face.level));
   orientation.push(b.nSign);
  }
  assert(orientation.every(s=>s===orientation[0]));
  boxes.push({lo,hi,extent,orient:orientation[0],solidShell:s.index,voidShell:j.index,voidRegion:ptr(j,'region'),faces:typedFaces.map(z=>[z.id,z.axis,z.nSign])});
 }
 assert(all('FACE',rosters.faces)&&all('EDGE',rosters.edges)&&all('VERTEX',rosters.vertices)&&all('FIN',rosters.fins)&&all('LOOP',rosters.loops));
 const O=boxes.filter(b=>b.orient===1),V=boxes.filter(b=>b.orient===-1);
 const pairs=[],exactFaceContacts=[],strictlySeparate=[];
 for(let i=0;i<boxes.length;i++)for(let j=i+1;j<boxes.length;j++){
  const a=boxes[i],b=boxes[j];
  const sep=disjoint(a,b);if(sep!==undefined)strictlySeparate.push([i,j,sep]);
  for(let k=0;k<3;k++){
   const l=[0,1,2].filter(u=>u!==k);
   if(!l.every(u=>a.lo[u]===b.lo[u]&&a.hi[u]===b.hi[u]))continue;
   const dir=a.hi[k]===b.lo[k]?1:b.hi[k]===a.lo[k]?-1:0;
   if(dir&&a.orient===1&&b.orient===1){
    const A=a.faces.find(([,axis,n])=>axis===k&&n===dir),B=b.faces.find(([,axis,n])=>axis===k&&n===-dir);
    assert(A&&B&&A[0]!==B[0]);exactFaceContacts.push([i,j,k,A[0],B[0]]);
   }
  }
  pairs.push([i,j,[0,1,2].map(k=>[sign(a.lo[k]-b.lo[k]),sign(a.hi[k]-b.hi[k]),sign(a.hi[k]-b.lo[k]),sign(b.hi[k]-a.lo[k])])]);
 }
 const exactStrictNestedBoxes=O.length===1&&V.length===2&&V.every(b=>strictBoxContain(O[0],b))&&disjoint(V[0],V[1])!==undefined;
 if(exactStrictNestedBoxes)assert(V.every(b=>!strictBoxContain(b,O[0])));
 const centralVoidsDisjointAxis=exactStrictNestedBoxes?disjoint(V[0],V[1]):null;
 assert(O.length===3&&V.length===0&&exactFaceContacts.length===2&&strictlySeparate.length===1);
 assert([...exactFaceContacts,...strictlySeparate].every(k=>k[2]===0));
 return {exactFaceContacts,strictlySeparate,body:body.index,selectedTransportBody:body.index+offset,exactStrictNestedBoxes,centralVoidsDisjointAxis,
   pairs,orientationSplit:[O.length,V.length],
   boundary:boxes.map(({orient,solidShell,voidShell,voidRegion,faces})=>({orient,solidShell,voidShell,voidRegion,faces})),
   tally,bounds:O.length===1?O[0]:null};
}
let result;
for(const f of fs.readdirSync(FIX,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(FIX,f)),h=hash(raw);if(h!==q.h)continue;
 assert(!result);
 const A=L.archive(raw),read=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
 const meta=JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
   input:JSON.stringify({[h]:{code:A.code,cmgr:read('CMgr'),header:read('CMgrHdr2')}})}))[h];
 const cfg=L.select(A,meta);
 assert.deepEqual(cfg,q.sel);assert(cfg.selected===0&&A.code===q.code);
 const Match=s=>{const xs=A.names.filter(x=>s.test(x));assert(xs.length===1);return xs[0];};
 const n=Match(/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i),p=Match(/^(?:Contents\/)?Config-0-Partition$/i);
 const stream=A.read(n),head=A.read(p);
 const sources=L.sourceRows({...A,names:[n,p],read(k){assert([n,p].includes(k));return k===n?stream:head;}},{ids:[0]},false).get(0);
 assert(sources.primary.length===1&&sources.primary[0].rows.every(b=>!b.faces)&&sources.local.length===frames.length);
 const selected=L.graphSections(sources,'native');assert(selected.M.faces.length===q.native.faces&&selected.M.bodies.length===q.native.bodies);
 let off=sources.primary[0].parsed.nodes.reduce((m,r)=>Math.max(m,r.index),0);
 const out=[],bb=[];
 for(const f0 of frames){
   const route=sources.local[f0.frame],part=route.parsed,b=route.rows;
   assert(b.length===1&&b[0].member===1);
   if(prior.some(j=>j.body===off+b[0].ptr)){
    const [a,z]=f0.offsets;assert(hash(stream)===f0.streamDigest&&a+4+stream.readUInt32LE(a)===z);
    const v=P.sections(stream.subarray(0,z),a,codec);assert(!v.error&&v.out.length===1&&v.out[0].kind==='plain');
    const x=Buffer.from(v.out[0].body),g=X.parse(x,true);
    assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian&&hash(x)===f0.expandedDigest);
    const nb=L.bodies(g);assert.deepEqual(nb,b);
    assert(selected.M.faces.filter(x=>x.body===off+b[0].ptr).length===18);
    const N=new Map(g.nodes.map(r=>[r.index,r])), {bounds,...j}=chamber(g,N,x,nb[0],off);
    bb.push(bounds);out.push({frame:f0.frame,expanded:hash(x),span:f0.offsets,...j});
   }
   off+=part.nodes.reduce((m,r)=>Math.max(m,r.index),0);
 }
 assert(out.length===3&&eq(out.map(q=>q.selectedTransportBody),prior.map(q=>q.body)));
 const outerSeparation=[];
 for(let i=0;i<bb.length;i++)for(let j=i+1;j<bb.length;j++)outerSeparation.push([i,j,bb[i]&&bb[j]?disjoint(bb[i],bb[j])??null:null]);
 result={h,config:cfg,code:A.code,ordinaryStream:hash(head),localStream:hash(stream),selectedBodyCount:selected.M.bodies.length,
    checkedOnly:out,outerSeparation};
}
assert(result);
console.log(JSON.stringify(result));
