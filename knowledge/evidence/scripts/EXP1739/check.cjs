'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===33);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const library=require(S+'/EXP1284/native_selection.cjs').library;
const sha=b=>createHash('sha256').update(b).digest('hex'), G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
const targets=new Map(),frames=[],globalIds=new Map(),counts={
  absentSchema:0,declaredWithoutStoredWidth:0,unmatchedDeclaredWidth:0,literalNullSentinel:0,literalZero:0,literalNegative:0
};
const families={},coveredByPrior={},examples={},byVersion={};
const shifts={nodeWitnessTrials:0,nodeWitnessMatches:0,slotTrials:0,slotMatches:0,oppositeEndianTrials:0,oppositeEndianMatches:0};
function key(h,i,j){return h+':'+i+':'+j;}
function probe(proof,offsets,label){
 const prior=new Map(JSON.parse(fs.readFileSync(proof)).frames.map(x=>[key(x.h,x.stream,x.frame),x]));
 const fd=fs.openSync(offsets,'r'),buf=Buffer.alloc(128*1024);
 const index=new Map();
 let filePos=0,lineStart=0,carry=Buffer.alloc(0),header=null;
 while(true){
  const n=fs.readSync(fd,buf,0,buf.length,filePos);
  if(!n)break;
  let a=0;
  while(a<n){
   const nl=buf.indexOf(10,a),end=nl<0||nl>=n?n:nl;
   if(header===null){
    const b=Buffer.concat([carry,buf.subarray(a,Math.min(a+128,end))]);
    const m=/^\["([a-f0-9]{64})",(\d+),(\d+),/.exec(b.toString('ascii'));
    if(m)header=key(m[1],Number(m[2]),Number(m[3]));
    else{
     assert(end===n&&b.length<128);
     carry=b;
    }
   }
   if(end<n){
    assert(header&&prior.has(header)&&!index.has(header));
    index.set(header,[lineStart,filePos+end]);
    lineStart=filePos+end+1;header=null;carry=Buffer.alloc(0);
   }
   a=end+1;
  }
  filePos+=n;
 }
 assert(lineStart===filePos&&prior.size===289&&index.size===289);
 return {
  label, prior, index,
  read(h,i,j){
   const k=key(h,i,j),[a,z]=index.get(k),p=prior.get(k),data=Buffer.alloc(z-a);
   assert(fs.readSync(fd,data,0,data.length,a)===data.length&&sha(data)===p.assignmentDigest);
   const row=JSON.parse(data);
   assert(row[0]===h&&row[1]===i&&row[2]===j&&row[3].length===p.spans);
   assert(row[3].every((x,n)=>x[0]<x[1]&&(!n||row[3][n-1][1]<=x[0])));
   prior.delete(k);index.delete(k);
   return [p,row[3]];
  },
  finish(){assert(!prior.size&&!index.size);fs.closeSync(fd);}
 };
}
const refs=['geometry','topology','syntax','attribute','precision','carrier','genericAttribute'].map((name,i)=>probe(referenceArgs[2*i],referenceArgs[2*i+1],name));
refs.push(probe(referenceArgs[15],referenceArgs[16],'storedIds'),probe(referenceArgs[17],referenceArgs[18],'valueArrays'));
refs.push(probe(referenceArgs[19],referenceArgs[20],'extendedStoredIds'));
refs.push(probe(referenceArgs[21],referenceArgs[22],'definitionCodes'));
refs.push(probe(referenceArgs[23],referenceArgs[24],'loopFace'));
refs.push(probe(referenceArgs[25],referenceArgs[26],'attributeChains'));
refs.push(probe(referenceArgs[27],referenceArgs[28],'vertexShellHeads'));
refs.push(probe(referenceArgs[29],referenceArgs[30],'attributeTypeIds'));
refs.push(probe(referenceArgs[31],referenceArgs[32],'lineSense'));
const faceRoleProof=new Map(JSON.parse(fs.readFileSync(referenceArgs[23])).frames.map(x=>[key(x.h,x.stream,x.frame),x]));
const faceRolesByFrame=new Map(fs.readFileSync(referenceArgs[24],'utf8').trimEnd().split('\n').map(x=>{const r=JSON.parse(x);return [key(r[0],r[1],r[2]),r];}));
assert(faceRolesByFrame.size===289);
const chart=new Map(JSON.parse(fs.readFileSync(referenceArgs[14])).frames.map(x=>[key(x.h,x.stream,x.frame),x]));
assert(chart.size===14);
for(const q of JSON.parse(fs.readFileSync(SC)))targets.set(q.h,[...(targets.get(q.h)??[]),q]);
function decode(b,r){
  assert(r.start>=0&&r.end<=b.length&&b.subarray(r.start+4,r.start+4+G.length).equals(G)
          &&r.start+4+b.readUInt32LE(r.start)===r.end);
  const tail=r.end-8;
  assert(b.subarray(tail,r.end).equals(Buffer.alloc(8)));
  let p=r.start+20,out=0;
  const chunks=[],pieces=[];
  while(p<tail){
    assert(p+8<=tail);
    const size=b.readUInt32LE(p),comp=b.readUInt32LE(p+4),e=p+8+comp;
    assert(comp&&e<=tail&&size+out<=r.bytes);
    const input=b.subarray(p+8,e);
    const dec=z.inflateSync(input,{maxOutputLength:Math.max(1,size),info:true});
    assert.equal(dec.engine.bytesWritten,input.length);
    assert.equal(dec.buffer.length,size);
    chunks.push([p,e,out,out+size]);
    pieces.push(dec.buffer);
    p=e;out+=size;
  }
  assert(p===tail&&out===r.bytes);
  assert.deepEqual(chunks,r.chunks);
  const bytes=Buffer.concat(pieces,out),parsed=P.sections(b.subarray(0,r.end),r.start,codec);
  assert(!parsed.error&&parsed.out.length===1&&parsed.out[0].kind==='plain');
  assert(bytes.equals(Buffer.from(parsed.out[0].body)));
  return bytes;
}
const memberTypes={12:['edge','vertex'],13:['body','region'],14:['shell','front_shell','surface','loop','sense'],15:['face','next','fin'],
16:['owner','previous','next','fin','curve'],17:['edge','other','loop','curve','vertex','sense','forward','backward'],
18:['owner','previous','next','point'],19:['body'],29:['owner','pvec'],30:['owner','pvec','direction'],50:['pvec','normal','sense']};
function integerBits(bits){
 const x=bits>>52n&2047n;
 assert(x!==2047n);
 const mantissa=(bits&((1n<<52n)-1n))+(x===0n?0n:1n<<52n);
 return (bits>>63n?-mantissa:mantissa)<<(x===0n?0n:x-1n);
}
const dot=(a,b)=>a.reduce((sum,x,i)=>sum+x*b[i],0n);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const minus=(a,b)=>a.map((x,i)=>x-b[i]);
const allZero=x=>x.every(v=>v===0n);
function inspect(b,g,r,frame){
 assert(g.header.schema===r.schema&&!g.header.littleEndian);
 const k=key(r.h,r.stream,r.frame),overlays=[];
 for(const ref of refs){
  const [old,ranges]=ref.read(r.h,r.stream,r.frame);
  assert(old.expandedDigest===frame.expandedDigest&&old.streamDigest===frame.streamDigest&&old.bytes===r.bytes&&old.code===r.code);
  assert.deepEqual(old.offsets,frame.offsets);
  assert(ranges.reduce((a,v)=>a+v[1]-v[0],0)===old.take);
  for(const [a,z] of ranges)overlays.push([a,z,ref.label]);
 }
 const ch=chart.get(k);chart.delete(k);
 if(ch){
  assert(ch.expandedDigest===frame.expandedDigest&&ch.streamDigest===frame.streamDigest&&ch.bytes===r.bytes);
  for(const [a,z] of ch.candidateSpans)overlays.push([a,z,'chart']);
 }
 overlays.sort((a,b)=>a[0]-b[0]);
 assert(overlays.every(([a,z],i)=>a>=0&&a<z&&z<=r.bytes&&(!i||overlays[i-1][1]<=a)));
 let pos=0;
 for(const [a,z] of overlays){
  while(r.labels[pos][1]<=a)pos++;
  assert(r.labels[pos][0]<=a&&z<=r.labels[pos][1]&&r.labels[pos][2]==='plain');
 }
 const roleRow=faceRolesByFrame.get(k);
 assert(roleRow&&sha(Buffer.from(JSON.stringify(roleRow)))===faceRoleProof.get(k).assignmentDigest);
 const faceRoles=new Map(roleRow[3].filter(x=>/^localLoopFace[.]FACE[.](surface|shell|front_shell)[.]/.test(x[2])).map(x=>[x[0],x]));
 const P=new Map(g.nodes.map(n=>[n.index,n])),fields=new Map(),is=g.spans.filter(s=>s.label==='node_index'),shape=new Map(g.edits.map(e=>[e.type,e.fields]));
 const idx=new Map(g.nodes.map((n,i)=>[n.index,is[i]]));
 assert(is.length===g.nodes.length);
 for(const s of g.spans){
  if(!s.node)continue;
  const n=P.get(s.node),f=s.label.slice(n.name.length+1);
  if(!memberTypes[n.type]?.includes(f))continue;
  const row=fields.get(n.index)??new Map();assert(!row.has(f));row.set(f,s);fields.set(n.index,row);
 }
 const field=(n,f)=>n&&fields.get(n.index)?.get(f);
 function ptr(p){
  if(p<0||p+2>b.length)return null;
  const q=b.readInt16BE(p);if(q>0)return [q-1,2];
  if(!q||p+4>b.length)return null;
  const hi=b.readInt16BE(p+2);return hi>0?[hi*32767-q-1,4]:null;
 }
 const checked=new Set();
 function node(n){
  if(checked.has(n.index))return;
  const a=idx.get(n.index),q=ptr(a.start);
  assert(q&&q[0]===n.index&&q[1]===a.end-a.start&&a.value===n.index&&b.readInt16BE(n.start)===n.type);
  checked.add(n.index);
 }
 function word(n,f){
  const s=field(n,f);if(!s)return undefined;
  const q=ptr(s.start),a=idx.get(n.index);
  assert(q&&q[0]===s.value&&s.value===n.values[f]&&s.start+q[1]===s.end&&s.kind==='p'&&s.start>=a.end&&s.end<=n.end);
  assert(shape.get(n.type).some(x=>x.name===f&&x.kind==='p'&&x.count===1));
  if(!q[0])assert(q[1]===2&&b.readInt16BE(s.start)===1);
  node(n);return q[0];
 }
 function chr(n,f){
  const s=field(n,f);
  if(!s)return undefined;
  assert(s.kind==='c'&&s.end-s.start===1&&s.value===String.fromCharCode(b[s.start])&&s.value===n.values[f]);
  assert(shape.get(n.type).some(x=>x.name===f&&x.kind==='c'&&x.count===1));node(n);
  return s.value;
 }
 function vec(n,f){
  const s=field(n,f);
  if(!s||s.kind!=='v'||s.end-s.start!==24||!Array.isArray(s.value)||s.value.length!==3)return null;
  const x=[0,8,16].map((j,i)=>{const v=b.readDoubleBE(s.start+j);return Number.isFinite(v)&&v!==-3.14158e13&&Object.is(v,s.value[i])?integerBits(b.readBigUInt64BE(s.start+j)):null;});
  node(n);return x.some(u=>u===null)?null:x;
 }
 const edges=new Map(),vertices=new Map(),primary=new Map();
 for(const n of g.nodes){
  if(n.type===16){const c=word(n,'curve');if(c)primary.set(c,(primary.get(c)??0)+1);}
  if(n.type!==12)continue;
  for(const [f,type,out] of [['edge',16,edges],['vertex',18,vertices]]){
   const members=[],seen=new Set();let p=word(n,f),back=0,failed=false;
   while(p){
    const e=P.get(p);
    if(e?.type!==type||seen.has(p)||word(e,'owner')!==n.index||word(e,'previous')!==back){failed=true;break;}
    seen.add(p);members.push(e);back=p;p=word(e,'next');
    if(p===undefined){failed=true;break;}
   }
   if(failed){bump(counts,'bodyRosterRefused.'+f);continue;}
   for(const e of members){assert(!out.has(e.index));out.set(e.index,n.index);}
  }
 }
 const local={},candidate=[],examples=[],loopsPerFace=new Map(),finsPerLoop=new Map(),finsPerEdge=new Map();
 for(const n of g.nodes){
  if(n.type===15)bumpObject(loopsPerFace,word(n,'face'));
  if(n.type===17){
   bumpObject(finsPerLoop,word(n,'loop'));bumpObject(finsPerEdge,word(n,'edge'));
  }
 }
 function bumpObject(m,k){if(k)m.set(k,(m.get(k)??0)+1);}
function finBody(shell){
 if(shell?.type!==13)return undefined;
 const b=word(shell,'body'),r0=word(shell,'region'),r=P.get(r0),rb=word(r,'body');
 const owners=new Set();
 if(b){if(P.get(b)?.type!==12)return undefined;owners.add(b);}
 if(r0){if(r?.type!==19||P.get(rb)?.type!==12)return undefined;owners.add(rb);}
 return owners.size===1?[...owners][0]:undefined;
}
const sgn=x=>x>0n?1:x<0n?-1:0;
function orientation(p,q,r){return sgn((q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]));}
const inBox=(a,b,p)=>[0,1].every(i=>p[i]>= (a[i]<b[i]?a[i]:b[i])&&p[i]<= (a[i]>b[i]?a[i]:b[i]));
function meet(a,b,c,d){
 const x=orientation(a,b,c),y=orientation(a,b,d),z=orientation(c,d,a),w=orientation(c,d,b);
 return x*y<0&&z*w<0||!x&&inBox(a,b,c)||!y&&inBox(a,b,d)||!z&&inBox(c,d,a)||!w&&inBox(c,d,b);
}
function check(f){
 const lit=chr(f,'sense'),s=field(f,'sense');
 if(lit!=='+'&&lit!=='-')return {status:lit===undefined?'senseAbsent':'otherLiteralSense'};
 bump(counts,lit==='+'?'literalPlus':'literalMinus');
 const surf=P.get(word(f,'surface')),back=word(f,'shell'),front=word(f,'front_shell');
 const native=['surface','shell','front_shell'];
 for(const role of native){
  const a=field(f,role),old=faceRoles.get(a.start);
  assert(old&&old[1]===a.end&&old[2].startsWith('localLoopFace.FACE.'+role+'.'));
  faceRoles.delete(a.start);
 }
 if(surf?.type!==50)return {status:'nonplanarSupport'};
 const shell=P.get(back),frontShell=P.get(front),b=finBody(shell);
 if(!b||finBody(frontShell)!==b)return {status:'ownAndFrontBodyUnproved'};
 const pOrigin=vec(surf,'pvec'),normal=vec(surf,'normal');
 if(!pOrigin||!normal||allZero(normal))return {status:'planeVectorRefused'};
 const l=P.get(word(f,'loop'));
 if(l?.type!==15||word(l,'face')!==f.index)return {status:'missingOwnedFaceLoop'};
 if(word(l,'next')!==0||loopsPerFace.get(f.index)!==1)return {status:'multipleOwnedLoopsOuterNotSelected'};
 const head=word(l,'fin'),fins=[],seen=new Set();let cur=head;
 while(cur&&!seen.has(cur)){
  const v=P.get(cur);
  if(v?.type!==17||word(v,'loop')!==l.index)return {status:'FINRingWrongLoop'};
  seen.add(cur);fins.push(v);cur=word(v,'forward');
 }
 if(!head||cur!==head||fins.length<3||fins.length!==finsPerLoop.get(l.index))return {status:'shortNonclosingOrIncompleteFINRing'};
 for(const [i,v] of fins.entries())
  if(word(v,'backward')!==fins[(i+fins.length-1)%fins.length].index)return {status:'FINForwardBackwardMismatch'};
 const V=[],Q=[],X=[],E=[];
 for(const q of fins){
  const e=P.get(word(q,'edge')),p=P.get(word(q,'other'));
  if(e?.type!==16||p?.type!==17||p.index===q.index||word(p,'other')!==q.index||word(p,'edge')!==e.index||
      ![q.index,p.index].includes(word(e,'fin'))||edges.get(e.index)!==b||finsPerEdge.get(e.index)!==2)
    return {status:'unverifiedOwnedEdgeOrReciprocalFIN'};
  const a=chr(q,'sense'),z=chr(p,'sense');
  if(!(a==='+'&&z==='-'||a==='-'&&z==='+'))return {status:'FINPairSenseRefused'};
  const line=P.get(word(e,'curve'));
  if(line?.type!==30||word(line,'owner')!==e.index)return {status:'notDirectOwnedLINE'};
  for(const h of [q,p]){
   const c=word(h,'curve');if(c===undefined||c&&c!==line.index)return {status:'alternateOrAbsentFINCurve'};
  }
  const v=P.get(word(q,'vertex')),p0=P.get(word(v,'point'));
  if(v?.type!==18||vertices.get(v.index)!==b||p0?.type!==29||word(p0,'owner')!==v.index)return {status:'notOwnedVertexPoint'};
  const x=vec(p0,'pvec');
  if(!x)return {status:'unvalidatedPoint'};
  V.push(v.index);Q.push(p0.index);X.push(x);E.push([e.index,line,p]);
 }
 if(new Set(V).size!==V.length||new Set(Q).size!==Q.length||new Set(E.map(q=>q[0])).size!==E.length)
   return {status:'repeatedVertexPointOrEdge'};
 if(new Set(X.map(v=>v.join(':'))).size!==X.length)return {status:'coincidentVertices'};
 for(const [i,[en,line,peer]] of E.entries()){
  const j=(i+E.length-1)%E.length;
  if(word(peer,'vertex')!==V[j])return {status:'peerVertexDoesNotMatchPreviousFIN'};
  const y=X[i],x=X[j],origin=vec(line,'pvec'),direction=vec(line,'direction');
  if(!origin||!direction||allZero(direction))return {status:'unvalidatedLineVector'};
  if(dot(normal,minus(y,pOrigin))!==0n)return {status:'literalPointPlaneMismatch'};
  if(!allZero(cross(direction,minus(y,origin)))||!allZero(cross(direction,minus(x,origin))))
   return {status:'literalPointLineMismatch'};
 }
 const drop=normal.findIndex(x=>x!==0n);
 const Y=X.map(x=>x.filter((_,i)=>i!==drop));
 for(let i=0;i<Y.length;i++){
  const j=(i+1)%Y.length,h=(i+2)%Y.length;
  if(!orientation(Y[i],Y[j],Y[h])&&(inBox(Y[i],Y[j],Y[h])||inBox(Y[j],Y[h],Y[i])))return {status:'adjacentStraightSegmentsOverlap'};
  for(let k=i+2;k<Y.length;k++){
   if(!i&&k===Y.length-1)continue;
   if(meet(Y[i],Y[j],Y[k],Y[(k+1)%Y.length]))return {status:'nonadjacentStraightSegmentsMeet'};
  }
 }
 const base=X[0],area=[0n,0n,0n];
 for(let i=1;i+1<X.length;i++){
  const z=cross(minus(X[i],base),minus(X[i+1],base));
  for(let j=0;j<3;j++)area[j]+=z[j];
 }
 const a=dot(area,normal);
 if(!a)return {status:'exactZeroOrientedArea'};
 const ps=chr(surf,'sense');
 bump(counts,ps==='+'?'checkedPlaneLiteralPlus':ps==='-'?'checkedPlaneLiteralMinus':'checkedPlaneOtherSense');
 const agrees=(a>0n)===(lit==='+');
 if((a>0n)!==(lit==='+'))bump(shifts,'reversingRingAgrees');
 bump(shifts,'reversingRingTrials');
 if(ps==='+'||ps==='-'){
  bump(counts,'planeSenseInteractionTrials');
  if((a*(ps==='+'?1n:-1n)>0n)===(lit==='+'))bump(counts,'planeSenseAdjustedAgreements');
 }
 for(const d of [-4,-2,2,4]){
  bump(shifts,'typeIndexSenseShiftTests');
  const p=idx.get(f.index),x=ptr(p.start+d);
  if(f.start+d>=0&&f.start+d+2<=b.length&&b.readInt16BE(f.start+d)===14&&x?.[0]===f.index&&b[s.start+d]===b[s.start])bump(shifts,'typeIndexSenseShiftMatches');
 }
 return {status:agrees?'matchesExactPlanarInnerFreeWinding':'contradictsExactPlanarInnerFreeWinding',uses:fins.length};
}
for(const f of g.nodes){
 if(f.type!==14)continue;
 const result=check(f),s=field(f,'sense');
 const k=result.status;bump(counts,k);bump(local,k);
 if(result.uses)bump(counts,'exactEligibleFINUses',result.uses);
 if(!['senseAbsent','otherLiteralSense'].includes(k)){
  const role=k==='matchesExactPlanarInnerFreeWinding'?'corroboratedByExactSinglePlanarLoop':'literalNamedSense';
  candidate.push([s.start,s.end,'localFaceSense.FACE.sense.'+role]);
  if(k!=='matchesExactPlanarInnerFreeWinding'&&k!=='nonplanarSupport'&&examples.length<8)
   examples.push([s.start,s.end,k,result.uses??null]);
 }
}
assert(!faceRoles.size);
 const out=[];let pi=0,ov=0,bytes=0,oldBytes=0;
 for(const [a,z,label] of candidate){
  while(r.labels[pi][1]<=a)pi++;
  const [lo,hi,known]=r.labels[pi];assert(lo<=a&&z<=hi);
  while(ov<overlays.length&&overlays[ov][1]<=a)ov++;
  if(known!=='plain'||overlays[ov]?.[0]<z){
   if(known==='plain')assert(overlays[ov][0]<=a&&z<=overlays[ov][1]);
   oldBytes+=z-a;continue;
  }
  bytes+=z-a;out.push([a,z,label]);
 }
 const row=JSON.stringify([r.h,r.stream,r.frame,out]);
 assert(out.every(([a,z],i)=>a<z&&(!i||out[i-1][1]<=a)));
 if(streamRanges)console.log(row);
 return {verifiedSpans:candidate.length,take:bytes,spans:out.length,oldBytes,assignmentDigest:sha(Buffer.from(row)),
          overlayBytes:overlays.reduce((n,s)=>n+s[1]-s[0],0),local,examples};
}
let oleLib;
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
  const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),ts=targets.get(h);
  if(!ts)continue;
  targets.delete(h);
  const o=M.isOLE2(raw)?O.read(raw):null,all=o?o.entries:M.readDirectory(raw);
  const ent=all.filter(e=>!o||e.type===2),cache=new Map();
  const archive=o?(oleLib??=library(R,S)).archive(raw):null;
  function read(e){
    if(o)return Buffer.from(o.stream(e));
    assert(e.size>=0&&e.size<=128*1024*1024);
    const b=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
    assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);
    return b;
  }
  const saves=H.saved(all.map(e=>e.name),n=>{
    assert(/(?:^|\/)History$/.test(n)); return read(ent.find(e=>e.name===n));
  });
  for(const t of ts){
    const e=ent[t.stream];
    assert.equal(t.container,o?'ole':'modern');
    assert.equal(t.code,saves.version??saves.history.at(-1)?.version);
    if(!cache.has(t.stream)){
      let name=e?.name;
      if(o){
        assert.equal(name,'LocalBodies');
        const names=archive.names.filter(n=>/^(?:Contents\/)?Config-\d+-FeatureBodies\/LocalBodies$/.test(n));
        assert.equal(names.length,1);
        [name]=names;
      }
      const m=/^(?:Contents\/)?Config-(\d+)-FeatureBodies\/LocalBodies$/.exec(name);
      assert(m);
      const b=read(e);
      if(o)assert(b.equals(archive.read(name)));
      assert.equal(b.length,t.streamSize);
      cache.set(t.stream,{b,config:Number(m[1]),digest:sha(b)});
    }
    const {b,config,digest}=cache.get(t.stream);
    const xt=decode(b,t),g=X.parse(xt,true);
    const prior=t.labels.reduce((s,[a,z,kind])=>s+(kind==='plain'?z-a:0),0);
    const proof={h,code:t.code,config,stream:t.stream,frame:t.frame,offsets:[t.start,t.end],bytes:t.bytes,
                 chunks:t.chunks.length,streamDigest:digest,expandedDigest:sha(xt),priorPlain:prior};
    bump(counts,'verifiedFrames');bump(counts,'priorPlainBytes',prior);
    if(g.error||!g.terminated||g.consumed!==g.total){
      bump(counts,'parseRefusals');
      frames.push({...proof,refusal:'incompleteNativeTransmit',stop:g.consumed});
      continue;
    }
    assert(!g.header.littleEndian);
    const census=inspect(xt,g,t,proof);
    bump(counts,'verifiedSpans',census.verifiedSpans);
    bump(counts,'newBytes',census.take);
    bump(counts,'newSpans',census.spans);
    bump(counts,'preservedEarlierBytes',census.oldBytes);
    frames.push({...proof,...census});

  }
}
assert(targets.size===0&&frames.length===289&&chart.size===0);
for(const ref of refs)ref.finish();
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
const index=createHash('sha256');
for(const f of frames)index.update(f.assignmentDigest+'\n');
const prior=frames.reduce((s,r)=>s+r.priorPlain-r.overlayBytes,0);
assert(prior===1831389);
if(!streamRanges)console.log(JSON.stringify({counts,shifts,earlierResidual:prior,
    coarseAfter:prior-counts.newBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
