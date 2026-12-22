'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const [R,ORI,NET,MANIFEST]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'), M=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const G=Buffer.from(P.GUID),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
/* physical OLE parent reader */
/* checked native frame decoder */
function controlRings(xt,C){
  const g=X.parse(xt,true);assert(!g.error&&g.terminated&&g.total===g.consumed);
  const N=new Map(g.nodes.map(n=>[n.index,n]));
  const spans=new Map(g.spans.filter(q=>q.node!==undefined).map(q=>[q.node+':'+q.label,q]));
  let pointerReads=0;
  function ptr(n,k){
    assert(n);
    const s=spans.get(n.index+':'+n.name+'.'+k);
    assert(s&&s.kind==='p'&&s.start>=n.start&&s.end<=n.end);
    const u=p=>g.header.littleEndian?xt.readInt16LE(p):xt.readInt16BE(p);
    const v=u(s.start);assert(v!==0&&s.end-s.start===(v>0?2:4));
    const id=v>0?v-1:u(s.start+2)*32767-v-1;
    assert.equal(id,n.values[k]);pointerReads++;
    return N.get(id);
  }
  function owner(n,kind){
    if(kind==='EDGE')return ptr(n,'owner');
    const shell=ptr(n,'shell'),region=ptr(shell,'region');
    return ptr(region,'body')??ptr(shell,'body');
  }
  function ring(carrierId,kind,field,next,prev,want){
    const carrier=N.get(carrierId),head=ptr(carrier,'owner');
    assert(head?.name===kind);
    const B=owner(head,kind);
    assert(B?.name==='BODY');
    const targets=g.nodes.filter(x=>x.name===kind&&ptr(x,field)===carrier);
    assert(targets.length===want.length&&targets.every(x=>want.includes(x.index)));
    const order=[];
    let n=head;
    while(!order.includes(n)){
      assert(n?.name===kind&&owner(n,kind)===B&&ptr(n,field)===carrier);
      order.push(n);
      const follower=ptr(n,next);
      assert(ptr(follower,prev)===n);
      n=follower;
    }
    assert(n===head&&order.length===targets.length&&order.every(n=>targets.includes(n)));
    return order.map(n=>n.index);
  }
  return {curveOrder:ring(C.checkedCurve,'EDGE','curve','next_on_curve','previous_on_curve',C.curveMembers),
          surfaceOrder:ring(C.checkedSurface,'FACE','surface','next_on_surface','previous_on_surface',C.surfaceMembers),
          pointerReads};
}
const sha=b=>createHash('sha256').update(b).digest('hex');
const scope=JSON.parse(fs.readFileSync(MANIFEST)),wanted=new Map(scope.net.map(([h,c,k])=>[h,{h,c,k}]));
const rows=[],C={completeFrames:0,memberOne:0,memberZero:0,memberMissing:0,otherMemberValue:0,edgeRings:0,faceRings:0};
const dRx=/^(?:Contents\/)?Config-(\d+)-FeatureBodies\/LocalBodies$/i;
const localName=/(?:^|\/)LocalBodies$/i;
function directory(raw){
  const ole=M.isOLE2(raw)?O.read(raw):null;
  const physical=ole?ole.entries:M.readDirectory(raw);
  assert(physical);
  const nodes=ole?compoundNames(raw,physical).filter(q=>q.e.type===2):physical.map(e=>({e,name:e.name}));
  return {ole,physical,nodes};
}
let control=null;
for(const f of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ORI,f));
 if(sha(raw)!==scope.control.h)continue;
 const {ole,nodes,physical}=directory(raw);
 const cand=nodes.filter(q=>Number(dRx.exec(q.name)?.[1])===scope.control.config);
 assert.equal(cand.length,1);
 const {e}=cand[0];
 const b=ole?Buffer.from(ole.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
 assert.equal(b.length,e.size);if(!ole)assert.equal(M.crc32(b),e.crc);
 assert.equal(sha(b),scope.control.stream);
 const {nativeFrame,...info}=scope.control;
 const xt=decode(b,nativeFrame);
 assert.equal(sha(xt),scope.control.expanded);
 control={...info,slot:physical.indexOf(e),container:ole?'OLE':'modern',bytes:b.length,
          checkedFrame:nativeFrame.frame,offsets:[nativeFrame.start,nativeFrame.end],
          rings:controlRings(xt,scope.control)};
 break;
}
assert(control);
for(const f of fs.readdirSync(NET).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(NET,f)),h=sha(raw), q=wanted.get(h);
 assert(q);wanted.delete(h);
 assert.equal(path.basename(f,path.extname(f)),h);
 const {ole,physical,nodes}=directory(raw);
 const local=nodes.filter(x=>localName.test(x.name));
 const ordinary=local.flatMap(x=>{const m=dRx.exec(x.name);return m?[[+m[1],physical.indexOf(x.e),x.e.size]]:[];});
 rows.push({...q,container:ole?'OLE':'modern',ordinary,unscoped:local.length-ordinary.length});
 C[q.k===null?'noNumericSelection':'numericSelection']=(C[q.k===null?'noNumericSelection':'numericSelection']??0)+1;
 const own=ordinary.filter(x=>q.k!==null&&x[0]===q.k);
 const category=own.length===0?'noExactSelectedArchive':own.length===1?'exactSelectedArchive':'ambiguousSelectedArchive';
 C[category]=(C[category]??0)+1;
 C['anyPhysicalLocalBodiesNames']=(C['anyPhysicalLocalBodiesNames']??0)+local.length;
 C['allExactNumberedArchiveNames']=(C['allExactNumberedArchiveNames']??0)+ordinary.length;
}
assert.equal(wanted.size,0);
assert.equal(rows.length,1000);
assert.equal(C.anyPhysicalLocalBodiesNames,0);
console.log(JSON.stringify({counts:C,control,rows}));
