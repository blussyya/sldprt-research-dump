const sheets1=JSON.parse(fs.readFileSync(process.env.ONE)).filter(q=>q.kind==='sheet'&&q.typedMember===1&&q.nativeFaceCount===1&&
 ['CYLINDER','CONE','SPUN_SURF'].includes(q.faces[0].kind)&&!q.h.startsWith('47b2b860'));
const sheetsN=JSON.parse(fs.readFileSync(process.env.MANY));
assert(sheets1.length===27&&sheetsN.length===37);
const expected=[...sheets1,...sheetsN];
const groups=new Map();
for(const x of expected){
 assert(x.config===0&&x.typedMember===1&&x.kind==='sheet'&&x.faces.length===x.nativeFaceCount);
 const v=groups.get(x.h)??[];v.push(x);groups.set(x.h,v);
}
const exactWanted=new Set(groups.keys()), globalResults=[];
for(const p of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(p)||p.split(path.sep).includes('.git'))continue;
 const raw=fs.readFileSync(path.join(ORI,p)),h=hash(raw);
 if(!exactWanted.has(h))continue;
 exactWanted.delete(h);
 const q=proof.get(h),M=graph(raw,q),g=M.sourceParsed,N=new Map(g.nodes.map(n=>[n.index,n]));
 assert(q.sel.selected===0);
 // Reuse the independently checked raw node binding and pointer decoding from EXP1758.
 /*RAW_BINDING*/
 function rationalWord(a,x){
 const u=a.readBigUInt64BE(x),ex=Number((u>>52n)&2047n);
 if(ex===2047||u===0xc2bc928f996e0000n)return null;
 const m=u&((1n<<52n)-1n), f=(u>>63n)?-1n:1n;
 return f*(ex?(((1n<<52n)|m)<<BigInt(ex-1)):m);
}
function field(n,k,units){
 const m=located(n), s=m.spans.get(m.n.index)?.get(n.name+'.'+k);
 assert(s&&s.start>=m.n.start&&s.end<=m.n.end&&s.end-s.start===8*units);
 assert(!m.le);
 return {raw:m.b.subarray(s.start,s.end),vals:Array.from({length:units},(_,i)=>rationalWord(m.b,s.start+8*i)),offset:s.start};
}
function compareVector(a,b){
 assert(a.raw.length===24&&b.raw.length===24);
 return {bits:a.raw.equals(b.raw),real:a.vals.every((v,i)=>v!==null&&v===b.vals[i])};
}
function pointFrom(f,b){
 const i=ptr(f,'vertex').i,v=N.get(i);
 if(!v||v.name!=='VERTEX'||ptr(v,'owner').i!==b.index)return null;
 const p=N.get(ptr(v,'point').i);
 if(!p||p.name!=='POINT'||ptr(p,'owner').i!==v.index)return null;
 return {p, f:field(p,'pvec',3)};
}
function curveWitness(es,l,r,b,z,si){
 const t=N.get(si), basis=N.get(ptr(t,'basis_curve').i), edge=N.get(z);
 assert(t.name==='TRIMMED_CURVE'&&basis);
 const f=ptr(l,'loop').i, ownerFace=f?N.get(ptr(N.get(f),'face').i):null;
 const ownerSurface=ownerFace?ptr(ownerFace,'surface').i:null;
 const spParent=basis.name==='SP_CURVE'?ptr(basis,'surface').i:null;
 const point1=field(t,'point_1',3),point2=field(t,'point_2',3);
 const parm1=field(t,'parm_1',1),parm2=field(t,'parm_2',1);
 const pf=pointFrom(l,b),pr=pointFrom(r,b);
 const relation=(p)=>p?[compareVector(p.f,point1),compareVector(p.f,point2)]:null;
 let evalLine=null;
 if(basis.name==='LINE'){
   const O=field(basis,'pvec',3),D=field(basis,'direction',3);
   const S=1n<<1074n;
   evalLine=[point1,point2].map((x,j)=>x.vals.every((v,i)=>v!==null&&O.vals[i]!==null&&D.vals[i]!==null&&
      [parm1,parm2][j].vals[0]!==null&&(v-O.vals[i])*S===D.vals[i]*[parm1,parm2][j].vals[0]));
 }
 return {aux:si,owner:ptr(t,'owner').i,basis:basis.index,basisType:basis.name,primary:z,primaryType:edge?.name??null,
   sameBasis:basis.index===z,spParent,ownerFace:ownerFace?.index??null,ownerSurface,
   spBindsFace:spParent!==null&&spParent===ownerSurface,fin:pf?.p.index??null,peer:pr?.p.index??null,
   finCompare:relation(pf),peerCompare:relation(pr),samePoints:compareVector(point1,point2),
   evalLine,parameterBits:[parm1.offset,parm2.offset]};
}


const picked=[];
 for(const item of groups.get(h)){
  const b=N.get(item.body), m=located(b);
  assert(b.name==='BODY'&&b.values.body_type===3);
  const member=atoms.find(a=>a.merged===b.index&&a.section===m.section);assert(member?.member===1);
  const edges=new Set(),verts=new Set(),faces=new Set(),fins=new Set(),curves=new Set(),points=new Set(),surfs=new Set();
  for(const n of g.nodes){
   if(n.type===16&&n.values.owner===b.index)edges.add(n.index);
   if(n.type===18&&n.values.owner===b.index)verts.add(n.index);
   if(n.type===14&&[n.values.shell,n.values.front_shell].some(k=>N.get(k)?.values.body===b.index))faces.add(n.index);
  }
  assert(edges.size===item.edgeCount&&faces.size===item.nativeFaceCount);
  assert(item.faces.every(o=>faces.has(o.face)&&N.get(o.face).values.node_id===o.faceId));
  const boundary={};
  const finsWithAlternative=[],carrierWithOwner=[],extraLinks=[],openVertices=[];
  const get=(n,k)=>ptr(n,k).i??0;
  for(const i of edges){
   const e=N.get(i),a=N.get(get(e,'fin')), peer=a&&N.get(get(a,'other')),z=get(e,'curve');
   if(z)curves.add(z);
   if(!a||!peer||a.type!==17||peer.type!==17||get(peer,'other')!==a.index||get(a,'edge')!==i||get(peer,'edge')!==i){
     extraLinks.push([i,'reciprocal FIN not confirmed']);continue;
   }
   for(const v of [a,peer]){
     fins.add(v.index);
     const s=get(v,'curve');
     if(s)finsWithAlternative.push([i,v.index,s,N.get(s)?.name??null,s===z,curveWitness(e,v,v===a?peer:a,b,z,s)]);
     if(!get(v,'vertex'))openVertices.push([i,v.index]);
   }
   for(const k of ['next_on_curve','previous_on_curve']){
     const r=ptr(e,k);if(r.i)extraLinks.push([i,k,r.i,N.get(r.i)?.name??null]);
   }
  }
  const pointsOffOwnedVertices=[];
  for(const i of verts){
   const v=N.get(i),p=N.get(get(v,'point'));
   if(p?.type===29&&get(p,'owner')===i)points.add(p.index);else pointsOffOwnedVertices.push(i);
  }
  for(const i of faces){
   const f=N.get(i),s=get(f,'surface');
   if(s)surfs.add(s);
  }
  for(const i of [...curves,...surfs]){
   const n=N.get(i);if(!n)continue;
   const root=ptr(n,'geometric_owner');
   if(root.i)carrierWithOwner.push([i,n.name,root.i]);
  }
  const rosters={edge:edges,vertex:verts,boundary_curve:curves,boundary_point:points,boundary_surface:surfs,
                 curve:curves,point:points,surface:surfs};
  for(const [k,s] of Object.entries(rosters)){
   const root=ptr(b,k), ids=[];
   let current=root.i??0, previous=0,why=null;
   while(current){
    const n=N.get(current);
    if(!n||ids.includes(current)){why='unreadable or cyclic';break;}
    if(get(n,'previous')!==previous){why='previous link disagrees';break;}
    ids.push(current);previous=current;current=get(n,'next');
   }
   boundary[k]={root,matched:ids.filter(i=>s.has(i)),outside:ids.filter(i=>!s.has(i)),missing:[...s].filter(i=>!ids.includes(i)),why};
  }
  const extraReverse=[];
  for(const n of g.nodes){
   const v=n.values;
   if(n.type===17&&edges.has(v.edge)&&!fins.has(n.index))extraReverse.push([n.index,n.name,'extra FIN for an owned EDGE',v.edge]);
   if(n.type===29&&verts.has(v.owner)&&!points.has(n.index))extraReverse.push([n.index,n.name,'extra POINT for an owned VERTEX',v.owner]);
   if([30,31,32,38,133,134,137,184].includes(n.type)&&edges.has(v.owner)&&!curves.has(n.index))
     extraReverse.push([n.index,n.name,'extra curve for an owned EDGE',v.owner]);
   if([50,51,52,53,54,56,59,60,67,68,124].includes(n.type)&&faces.has(v.owner)&&!surfs.has(n.index))
     extraReverse.push([n.index,n.name,'extra support for an owned FACE',v.owner]);
   if(n.type===141&&(curves.has(v.shared_geometry)||surfs.has(v.shared_geometry)))
     extraReverse.push([n.index,n.name,'shared relation to a primary carrier',v.shared_geometry]);
  }
  const ownFaces=item.faces.map(q=>q.face);
  assert(ownFaces.every(i=>g.nodes.find(n=>n.index===i)?.type===14));
  const others=member.atom==null?[]:atoms.filter(a=>a.atom===member.atom&&a.merged!==member.merged).map(a=>[a.merged,a.section,a.member]);
  picked.push({h,code:item.code,config:item.config,body:b.index,section:m.section,faceCount:faces.size,
    edgeCount:edges.size,curveCount:curves.size,pointCount:points.size,surfaceCount:surfs.size,
    didNotBindPoint:pointsOffOwnedVertices.length,nullFinVertex:openVertices.length,
    boundary,extraReverse,finsWithAlternative,carrierWithOwner,extraLinks,otherAtoms:others});
 }
 globalResults.push(...picked);
}
assert(exactWanted.size===0&&globalResults.length===64);
console.log(JSON.stringify(globalResults.sort((a,b)=>a.h.localeCompare(b.h)||a.body-b.body)));
