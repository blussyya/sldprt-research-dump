const {membership:q,prior,nonunit}=JSON.parse(fs.readFileSync(MAN));
const U=exact(1),uu=U*U,sq=a=>dot(a,a),zero=a=>!a.some(Boolean);
const tally=(C,k)=>C[k]=(C[k]??0)+1;
function bin(n,d){
 if(!n)return null;
 assert(n>0n&&d>0n);
 let k=n.toString(2).length-d.toString(2).length;
 if(k<0?(n<<BigInt(-k))<d:n<(d<<BigInt(k)))k--;
 return [k,k+1];
}
function exactWord(k){
 if(k===0n)return true;
 const bits=(k<0n?-k:k).toString(2);
 return bits.length<=2098&&bits.replace(/0+$/,'').length<=53;
}
function roundsTo(word,ideal){
 const b=Buffer.alloc(8);b.writeDoubleBE(word);
 const w=b.readBigUInt64BE(); const at=exact(word);
 if(!at)return ideal===0n;
 const read=x=>{b.writeBigUInt64BE(x);return exact(b.readDoubleBE());};
 const lo=read(word>0?w-1n:w+1n),hi=read(word>0?w+1n:w-1n);
 const l=lo+at,r=hi+at,t=2n*ideal;
 return (l<t&&t<r)||((t===l||t===r)&&!(w&1n));
}
let output=null;
for(const name of fs.readdirSync(FIX,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(FIX,name)),h=hash(raw);
 if(h!==q.h)continue;
 assert(output===null);
 const A=L.archive(raw),pick=n=>{const k=A.exact(n);return k?A.read(k).toString('base64'):null;};
 const meta=JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
   input:JSON.stringify({[h]:{code:A.code,cmgr:pick('CMgr'),header:pick('CMgrHdr2')}})}))[h];
 const cfg=L.select(A,meta);assert.deepEqual(cfg,q.sel);assert(cfg.selected===0&&A.code===prior.code);
 const find=re=>{const t=A.names.filter(n=>re.test(n));assert(t.length===1);return t[0];};
 const ordinary=find(/^(?:Contents\/)?Config-0-Partition$/i), local=find(/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i);
 const stream=A.read(local),first=A.read(ordinary);
 const allow={...A,names:[ordinary,local],read(n){assert([ordinary,local].includes(n));return n===local?stream:first;}};
 const routes=L.sourceRows(allow,{ids:[cfg.selected]},false).get(cfg.selected);
 assert(routes.primary.length===1&&routes.local.length===1&&routes.primary[0].parsed);
 assert(routes.primary[0].rows.every(b=>!b.faces));
 const derived=L.graphSections(routes,'native');assert(derived.M.faces.length===q.native.faces&&derived.M.bodies.length===1);
 assert(hash(stream)===prior.streamDigest);
 const [offset,end]=prior.offsets;
 assert(end===offset+4+stream.readUInt32LE(offset));
 const branch=P.sections(stream.subarray(0,end),offset,codec);
 assert(!branch.error&&branch.out.length===1&&branch.out[0].kind==='plain'&&branch.out[0].start===offset);
 const x=Buffer.from(branch.out[0].body);
 assert(x.length===prior.bytes&&hash(x)===prior.expandedDigest);
 const g=X.parse(x,true), N=new Map(g.nodes.map(n=>[n.index,n])), M=B.build(g), members=L.bodies(g);
 assert(g.terminated&&!g.error&&g.total===g.consumed&&!g.header.littleEndian);
 assert(members.length===1&&members[0].member===1&&members[0].type==='solid');
 const [b]=members, top=topology(g,b,N);
 assert(!Object.keys(top.failures).length&&top.regions===2&&top.shells===2&&top.vertexLinks.interiorCycle===40&&top.roles.twoAttachedFINs===60);
 assert(top.rosters.bodyRegions[0]===2&&top.rosters.bodyRegions[1]===null&&top.rosters.bodyEdges[0]===60&&top.rosters.bodyEdges[1]===null&&top.rosters.bodyVertices[0]===40&&top.rosters.bodyVertices[1]===null);
 const regionRoles=g.nodes.filter(n=>n.type===19&&n.values.body===b.ptr).map(n=>n.values.type).sort();
 assert.deepEqual(regionRoles,['S','V']);
 assert(top.regionShells.every(r=>r[1]===1&&r[2][0]===1&&r[2][1]===null));
 assert(top.faceRosters.map(([,t])=>t.map(([,n,p])=>{assert(p[1]===null&&p[0]===n);return n;}).join(',')).sort().join(';')==='0,22;22,0');
 function plane(r){const s=N.get(r?.values.surface);assert(r?.type===14&&s?.name==='PLANE'&&ptr(s,'owner')===r.index);return s;}
 const spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const ids=g.spans.filter(s=>s.label==='node_index');assert(ids.length===g.nodes.length);
 const byI=new Map(g.nodes.map((n,i)=>[n.index,ids[i]]));
 let rawReads=0;
 function readPtr(at,z){
  const a=x.readInt16BE(at);if(a>0){assert(z-at===2);return a-1;}
  const u=x.readInt16BE(at+2);assert(a<0&&u>0&&z-at===4);return u*32767-a-1;
 }
 function field(n,k,kind){
  const i=byI.get(n.index),s=spans.get(n.index+':'+n.name+'.'+k);
  assert(x.readInt16BE(n.start)===n.type&&readPtr(i.start,i.end)===n.index);
  assert(s?.kind===kind&&s.start>=n.start&&s.end<=n.end,n.name+'.'+k);rawReads++;
  return s;
 }
 function ptr(n,k){const s=field(n,k,'p');const y=readPtr(s.start,s.end);assert.equal(y,n.values[k]);return y;}
 function senseRaw(n){const s=field(n,'sense','c');assert(s.end===s.start+1);const c=String.fromCharCode(x[s.start]);assert.equal(c,n.values.sense);return sense(c);}
 function val(n,k,len){
  const s=field(n,k,len===1?'f':'v'), p=[n.values[k]].flat();
  assert(s.end-s.start===8*len&&p.length===len);
  const v=p.map((v,i)=>{
   const j=s.start+i*8;
   assert(Number.isFinite(v)&&Object.is(v,x.readDoubleBE(j))&&x.readBigUInt64BE(j)!==0xc2bc928f996e0000n);
   return exact(v);
  });
  return [len===1?v[0]:v,[s.start,s.end]];
 }
 const priorEdges=new Map(prior.rows.map(r=>[r.edge,r])), alt=new Map(nonunit.rows.map(r=>[r.edge,r]));
 const counts={}, rows=[], polyl=new Map();
 const base=prior.rows.find(r=>r.status==='exact finite LINE cut');
 for(const e of g.nodes.filter(n=>n.type===16&&n.values.owner===b.ptr)){
  const p=priorEdges.get(e.index);assert(p);priorEdges.delete(e.index);
  const t=N.get(ptr(e,'curve')),l=N.get(ptr(t,'basis_curve'));
  assert(t?.name==='TRIMMED_CURVE'&&l?.name==='LINE'&&ptr(t,'owner')===e.index&&ptr(e,'owner')===b.ptr);
  const a=N.get(ptr(e,'fin')),o=N.get(ptr(a,'other'));
  assert(a?.type===17&&o?.type===17&&ptr(o,'other')===a.index&&ptr(a,'edge')===e.index&&ptr(o,'edge')===e.index);
  assert(senseRaw(o)===-1&&senseRaw(a)===1&&ptr(o,'curve')===0&&ptr(a,'curve')===0);
  assert(t.index===p.trim&&l.index===p.line&&b.ptr===p.body);
  assert.deepEqual([o.index,a.index],p.finOrder);
  const order=[o,a].map(f=>{
   const v=N.get(ptr(f,'vertex')), ep=N.get(ptr(v,'point')), loop=N.get(ptr(f,'loop')),
         face=N.get(ptr(loop,'face')), support=plane(face);
   assert(v.type===18&&ep.type===29&&loop.type===15&&ptr(ep,'owner')===v.index&&ptr(v,'owner')===b.ptr);
   const [P,ps]=val(ep,'pvec',3),[n]=val(support,'normal',3),[O]=val(support,'pvec',3);
   assert(!zero(n));
   return {point:ep.index,v:v.index,face:face.index,loop:loop.index,fin:f.index,support:support.index,P,ps,n,O};
  });
  assert(order[0].v!==order[1].v&&order[0].face!==order[1].face);
  assert.deepEqual([order[1].face,order[0].face],p.faceIds);
  assert.deepEqual(order.map(y=>({p:y.point,v:y.v,offsets:y.ps})),p.actualEndpointWords);
  const inputs={};
  for(const [k,n,field,len] of [['lineOrigin',l,'pvec',3],['lineDirection',l,'direction',3],['trim1',t,'point_1',3],
                         ['trim2',t,'point_2',3],['param1',t,'parm_1',1],['param2',t,'parm_2',1]]){
   const [v,at]=val(n,field,len);assert.deepEqual(at,p.fieldOffsets[k]);inputs[k]=v;
  }
  const {lineOrigin:O,lineDirection:D,trim1:T0,trim2:T1,param1:t0,param2:t1}=inputs;
  const V=order.map(z=>z.P),tList=[t0,t1], span=t1-t0, norm=sq(D), expected=senseRaw(t)*senseRaw(l);
  assert(!zero(D)&&span!==0n&&sign(span)===expected&&sign(dot(D,subtract(V[1],V[0])))===expected);
  assert(eq(T0,V[0])&&eq(T1,V[1])&&!eq(T0,V[1]));
  const param=tList.map((s,i)=>D.map((u,j)=>U*(V[i][j]-O[j])-u*s));
  const freeLine=V.map(y=>cross(subtract(y,O),D));
  const good=param.map(zero), onLine=freeLine.map(zero);
  assert.deepEqual(good,p.rawAffinePointEqualsFinVertex);assert.deepEqual(onLine,p.finVertexOnLiteralInfiniteLine);
  assert.deepEqual(good,p.rawAffinePointEqualsTrim);
  const planes=order.map(({face,support,n,O:po})=>{
   const slope=dot(D,n),constant=dot(subtract(O,po),n), end=V.map(y=>dot(subtract(y,po),n));
   assert(end.every(y=>y===0n));
   const lc=slope?'transverse':constant?'parallelDisjoint':'contained';
   tally(counts,'lineToPlane:'+lc);
   return {face,support,status:lc,signs:[sign(constant),sign(slope)]};
  });
  tally(counts,'bothSavedPointsIdenticalToFIN');
  const g2=param.map(z=>bin(sq(z),uu*uu)), q2=freeLine.map(z=>bin(sq(z),norm*uu));
  let alternative=null;
  if(norm===uu){
   tally(counts,good.every(Boolean)?'exactUnitCut':'unitParameterConflict');
   assert(good.every(Boolean)||good.filter(Boolean).length===1);
   assert(onLine.every(Boolean)&&planes.every(p=>p.status==='contained'));
   alternative=V.map((v,i)=>{
    const W=subtract(v,O), proj=dot(W,D);
    assert(proj%U===0n);
    const ideal=proj/U;
    assert(W.every((y,k)=>y*U===D[k]*ideal));
    assert.equal(ideal===tList[i],good[i]);
    const exactlyBinary64=exactWord(ideal);
    const roundsToSaved=roundsTo(i?t.values.parm_2:t.values.parm_1,ideal);
    if(!good[i])tally(counts,'diagnosticUnitAlternateEndpoint:'+String(exactlyBinary64)+':'+String(roundsToSaved));
    return {exactlyBinary64,roundsToSaved,equalsSaved:ideal===tList[i]};
   });
  }else{
   tally(counts,'nonunitEndpointOffEntireLine');
   assert(freeLine.every((cp,i)=>{
    const a=subtract(V[i],O), p=dot(a,D);
    return sq(cp)===norm*sq(a)-p*p;
   }));
   const ante=alt.get(e.index);assert(ante&&onLine.filter(x=>!x).length===1&&planes.some(p=>p.status!=='contained'));
   assert.deepEqual(onLine,ante.checks.vertex.endpoints.map(z=>z.collinear));
   alt.delete(e.index);
  }
  rows.push({edge:e.index,line:l.index,trim:t.index,unit:norm===uu,onLine,exactLiteralParameterEndpoints:good,
      alternativeUnitParameterDiagnostics:alternative,actual:order.map(({face,loop,fin,v,point})=>[face,loop,fin,v,point]),planes,parameterGapSquaredMetres:g2,completeLineGapSquaredMetres:q2});
 }
 assert(!priorEdges.size&&!alt.size&&rows.length===60&&M.faces.length===22&&M.vertices.size===40&&M.edges.size===60);
 output={h,code:A.code,config:cfg,identity:{ordinaryStream:hash(first),stream:hash(stream),expanded:hash(x),offsets:[offset,end]},
   body:b.ptr,member:b.member,top,rawTypedReads:rawReads,counts,rows:rows.sort((a,b)=>a.edge-b.edge)};
}
assert(output);
console.log(JSON.stringify(output));
