'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,ROOT,S]=process.argv.slice(1).map(x=>path.resolve(x));
const input=require('node:child_process').execFileSync('python3',['-B',S+'/EXP2464/scope.py',S],{maxBuffer:64<<20});
function legalAudit(rows,nodes,attrs,stage,bytes,d,baseSpans,baseLittle){
 const tally=rows.legalAudit??={},first=rows.legalFirst??={},distinct=rows._definitions??=new Map(),shifted=rows.legalShifted??={};
 function bump(o,k,n=1){o[k]=(o[k]??0)+n;}
 function site(n,f){
  const delta=!!n.fieldSites,span=delta?n.fieldSites[f]:baseSpans.get(n.index)?.[f];
  assert(span&&span.length===2&&span[1]>span[0]);
  const [start,end]=span,b=delta?d:bytes;
  assert(start>=n.start&&end<=n.end&&end<=b.length);
  return {b,start,end,delta,le:!delta&&baseLittle};
 }
 function ptr(n,f){
  const x=site(n,f),{b,start,end,delta,le}=x;
  const i16=p=>le?b.readInt16LE(p):b.readInt16BE(p);
  const word=i16(start);assert(word!==0);
  const width=word>0?2:4,raw=word>0?word-1:i16(start+2)*32767-word-1;
  assert.equal(end-start,width+(delta?1:0));assert.equal(raw,n.values[f]);
  if(delta)assert.equal(b[start+width],n.pointerTags[f][0]);
  return x;
 }
 for(const a of attrs){
  if(a.name!=='ATTRIBUTE')continue;
  const ds=ptr(a,'definition'),os=ptr(a,'owner'),def=nodes.get(a.values.definition),o=nodes.get(a.values.owner);
  if(!def||def.name!=='ATTRIB_DEF'||!o){bump(tally,['missing',!def?null:def.name,!o?null:o.name].join(':'));continue;}
  const flags=def.values.legal_owners;
  if(!Array.isArray(flags)||flags.some(x=>typeof x!=='boolean')){bump(tally,['unknown',o.name,flags?.length].join(':'));continue;}
  const x=site(def,'legal_owners'),{b,start,end,delta,le}=x;
  assert.equal(end-start,flags.length);assert.deepEqual([...b.subarray(start,end)],flags.map(v=>+v));
  const ownerBytes=o.fieldSites?d:bytes,ownerLE=!o.fieldSites&&baseLittle;
  assert.equal(ownerLE?ownerBytes.readInt16LE(o.start):ownerBytes.readInt16BE(o.start),o.type);
  const mask=flags.reduce((m,v,i)=>m+(v?2**i:0),0),k=[o.name,flags.length,mask].join(':');
  bump(tally,k);
  const witness=[stage,a.index,ds.delta?1:0,ds.start,os.start,def.index,delta?1:0,start,end,o.index,o.type,o.fieldSites?1:0,o.start];
  first[k]??=witness;
  const identity=[delta?1:0,start,end,o.name].join(':');
  if(!distinct.has(identity)){
   const shifts=[-2,-1,1,2].map(j=>start+j>=def.start&&end+j<=def.end&&b.subarray(start+j,end+j).equals(b.subarray(start,end)));
   const v=shifted[k]??=[0,0,0,0];
   for(let i=0;i<4;i++)v[i]+=+shifts[i];
   distinct.set(identity,k);
  }
 }
}

const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const G=Buffer.from(P.GUID),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
function compoundNames(raw,entries){
    const u=at=>raw.readUInt32LE(at),sectorSize=2**raw.readUInt16LE(30);
    const terminal=0xfffffffe,empty=0xffffffff,sector=n=>(n+1)*sectorSize;
    const words=(at,n)=>Array.from({length:n},(_,i)=>u(at+4*i));
    const ids=words(76,109);
    for(let i=0,n=u(68);i<u(72);i++){
        const start=sector(n);
        ids.push(...words(start,sectorSize/4-1));
        n=u(start+sectorSize-4);
    }
    const fat=ids.filter(x=>x!==empty).flatMap(n=>words(sector(n),sectorSize/4));
    const seen=new Set(),table=[];
    let nextEntry=0;
    for(let n=u(48);n!==terminal;n=fat[n]){
        assert(n<fat.length&&!seen.has(n));
        seen.add(n);
        const base=sector(n);
        for(let p=base;p<base+sectorSize;p+=128){
            const type=raw[p+66];
            if(!type){table.push(null);continue;}
            const e=entries[nextEntry++];
            assert(e&&e.type===type&&e.start===u(p+116));
            assert.equal(raw.toString('utf16le',p,p+raw.readUInt16LE(p+64)-2),e.name);
            table.push({e,left:u(p+68),right:u(p+72),child:u(p+76),parent:null});
        }
    }
    assert.equal(nextEntry,entries.length);
    const visited=new Set(),root=table.find(q=>q?.e.type===5);
    assert(root);
    const pending=[[root.child,root]];
    while(pending.length){
        const [i,parent]=pending.pop();
        if(i===empty)continue;
        assert(table[i]&&!visited.has(i));
        visited.add(i);
        const q=table[i];q.parent=parent;
        pending.push([q.left,parent],[q.right,parent]);
        if(q.e.type===1)pending.push([q.child,q]);
    }
    return table.filter(Boolean).map(q=>{
        const e=q.e;
        const parent=q.parent?.e.name??'';
        if(e.type===2&&e.name==='LocalBodies'&&/^Config-\d+-FeatureBodies$/.test(parent))
            return {name:parent+'/LocalBodies',e,compoundParent:true};
        return {name:e.name,e,compoundParent:false};
    });
}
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

const spec=JSON.parse(input),sha=b=>createHash('sha256').update(b).digest('hex');
const W=new Map(),frames=[],proof=[];
for(const [r,n] of spec.scopes){const a=W.get(r.h)??[];a.push([r,n]);W.set(r.h,a);}
const sh=[-4,-2,2,4];
function cstring(b,at,stop){
   let p=at;if(p+4>stop||b[p]!==255||b.readUInt16LE(p+1)!==65534)return;
   p+=3;
   let n=b[p++];
   if(n===255){if(p+2>stop)return;n=b.readUInt16LE(p);p+=2;
      if(n===65535){if(p+4>stop)return;n=b.readUInt32LE(p);p+=4;}}
   if(!n||p+2*n>stop)return;
   return p+2*n;
}
function fields(b,end,start,frameSize){
   const w=start-end;
   if(end<0||start+4>b.length||![10,18].includes(w))return;
   const p=end+(w===18?8:0);
   if(b[p+4]!==0||b[p+9]!==0||b.readUInt32LE(p+5)!==frameSize+1)return;
   return {layout:w,wordAt:p,flag:b.readUInt32LE(p),reserved:w===18?b.readUInt32LE(end):null,
           declaredSections:w===18?b.readUInt32LE(end+4):null};
}
function finish(store){
   for(const x of store.values()){
      assert.equal(x.end,x.b.length);assert.equal(x.entries.length,x.declared);
      for(const entry of x.entries){
         if(entry.header?.declaredSections!==null&&entry.header?.declaredSections!==undefined)
           assert.equal(entry.header.declaredSections,entry.frames.length);
      }
   }
}
const tag=['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','ENT_TIME_STAMP_2001','BODY_IN_LIGHTWEIGHT_PERM'];
const geometryTypes=new Set(['LINE','CIRCLE','ELLIPSE','PLANE','CYLINDER','CONE','TORUS','SPHERE','POINT','BSPLINE_VERTICES','KNOT_SET','SPUN_SURF','SWEPT_SURF']);
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f));
 const h=sha(raw),scope=W.get(h);if(!scope)continue;W.delete(h);
 const ole=M.isOLE2(raw)?O.read(raw):null, dir=ole?ole.entries:M.readDirectory(raw);
 const entries=ole?compoundNames(raw,dir).filter(x=>x.e.type===2):dir.map(e=>({e,name:e.name}));
 const archive=new Map(),walk=new Map();
 for(const [r,s]of scope){
   const q=entries[s.stream];
   assert(q&&new RegExp('^(?:Contents/)?Config-'+r.config+'-FeatureBodies/LocalBodies$','i').test(q.name));
   assert.equal(entries.filter(e=>e.name===q.name).length,1);
   const e=q.e;
   if(!archive.has(s.stream)){
      const b=ole?Buffer.from(ole.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size,info:true});
      if(ole)archive.set(s.stream,b);
      else{
        assert.equal(b.engine.bytesWritten,e.compSize);assert.equal(M.crc32(b.buffer),e.crc);
        archive.set(s.stream,b.buffer);
      }
   }
   const b=archive.get(s.stream);
   assert.equal(b.length,s.streamSize);assert.equal(sha(b),r.streamDigest);
   const p=s.start,q0=s.end,n0=q0-p;
   let state=walk.get(s.stream);
   if(!state){state={b,end:4,declared:b.readUInt32LE(0),entries:[]};walk.set(s.stream,state);}
   const start=state.end,nameEnd=cstring(b,start,p);
   const header=nameEnd?fields(b,nameEnd,p,n0):null;
   let entry=state.entries.at(-1),mode;
   if(header){
      mode='named'; entry={header,frames:[]};state.entries.push(entry);
   }else if(entry&&p-start===10&&b.subarray(start,start+5).equals(Buffer.alloc(5))&&
       b[start+9]===0&&b.readUInt32LE(start+5)===n0+1){
      mode='continuation';
   }else{
      throw Error('unsupported archive prelude '+h+' '+s.stream+' '+p);
   }
   const frameHead={mode,entryAt:start,nameEnd:nameEnd??null,header,
                    wrongFraming:header?sh.map(d=>Boolean(fields(b,nameEnd+d,p+d,n0))):[],
                    shiftedWords:header?sh.map(d=>b.readUInt32LE(header.wordAt+d)):[]};
   entry.frames.push(frameHead);state.end=q0;
   const x=decode(b,s),g=X.parse(x,true);
   assert.equal(sha(x),r.expandedDigest);
   assert(!g.error&&g.terminated&&g.consumed===g.total);
   const N=new Map(g.nodes.map(n=>[n.index,n])),spans=new Map(g.spans.filter(p=>p.node!==undefined).map(p=>[p.node+':'+p.label,p]));
   const P0=(n,k)=>spans.get(n.index+':'+n.name+'.'+k);
   const le=g.header.littleEndian, word=p=>le?x.readInt16LE(p):x.readInt16BE(p);
   function p0(position,end){
     const a=word(position),w=a<0?4:2;assert(a!==0&&position+w<=end);
     const h=w===4?word(position+2):0;assert(w===2||h>0);
     return [w===2?a-1:h*32767-a-1,w];
   }
   function ptr(n,k){
     if(!n)return;
     const a=P0(n,k);if(!a||a.end===a.start)return;
     assert(a.kind==='p'&&a.start>=n.start&&a.end<=n.end);
     const [id,w]=p0(a.start,a.end);assert.equal(w,a.end-a.start);assert.equal(id,n.values[k]);
     return N.get(id);
   }
   const B=g.nodes.filter(n=>n.name==='BODY');
   assert.equal(B.length,1);
   const [owner]=B, attrs={};
   for(const n of g.nodes){
     if(n.name!=='ATTRIBUTE'||ptr(n,'owner')!==owner)continue;
     const def=ptr(n,'definition'),id=ptr(def,'identifier');
     assert(def?.name==='ATTRIB_DEF'&&id?.name==='ATT_DEF_ID');
     const name=id.values.string;
     if(!tag.includes(name))continue;
     const s=P0(n,'fields');assert(s.kind==='p'&&Array.isArray(s.value));
     const A=[];let at=s.start;
     for(const v of s.value){const [q,w]=p0(at,s.end);assert.equal(v,q);A.push(N.get(q));at+=w;}
     assert.equal(at,s.end);
     const ins=A.filter(q=>q?.name==='INT_VALUES');assert.equal(ins.length,1);
     const v=ins[0],data=P0(v,'values');
     assert(data.kind==='d'&&data.end-data.start===4&&v.values.values.length===1);
     const value=le?x.readInt32LE(data.start):x.readInt32BE(data.start);
     assert.equal(value,v.values.values[0]);
     assert(!attrs[name]);attrs[name]=[value,data.start,data.end];
   }
   const F0=g.nodes.filter(n=>n.name==='FACE');
   assert(F0.every(f=>['shell','front_shell'].some(k=>{
      const sh=ptr(f,k);
      return sh?.name==='SHELL'&&(ptr(sh,'body')===owner||ptr(ptr(sh,'region'),'body')===owner);
   })));

   const baseSpans=new Map();for(const s of g.spans){if(!s.node||!/^ATTRIB(?:UTE|_DEF)\./.test(s.label))continue;
     const v=baseSpans.get(s.node)??{};v[s.label.split('.')[1]]=[s.start,s.end];baseSpans.set(s.node,v);
   }
   const audit={};legalAudit(audit,N,g.nodes,0,x,null,baseSpans,g.header.littleEndian);
   const defs={};for(const k of (audit._definitions??new Map()).values())defs[k]=(defs[k]??0)+1;
   proof.push({h:r.h,i:r.stream,j:r.frame,c:r.code,cfg:r.config,streamDigest:r.streamDigest,expandedDigest:r.expandedDigest,counts:audit.legalAudit??{},first:audit.legalFirst??{},definitions:defs,shifts:audit.legalShifted??{}});
   frames.push({h:r.h,i:r.stream,j:r.frame,c:r.code,cfg:r.config,streamDigest:r.streamDigest,
       expandedDigest:r.expandedDigest,frame:r.offsets,owner:owner.index,member:attrs[tag[3]]?.[0]??null,
       memberSpan:attrs[tag[3]]?.slice(1)??null,...frameHead});
 }
 finish(walk);
}
assert.equal(W.size,0);assert.equal(frames.length,289);
const C={},bump=k=>C[k]=(C[k]??0)+1;
const by=new Map();
const label=v=>v===null?'missing':String(v);
for(const f of frames){
  bump(f.mode);
  bump(f.mode+' member '+label(f.member));
  if(!f.header)continue;
  bump('layout'+f.header.layout);bump('flag'+f.header.flag+' member '+label(f.member));
  if(f.member===0||f.member===1){
     if(f.header.flag!==1-f.member)bump('inverseCounterexample');
     else bump('exactInverse');
     for(let k=0;k<sh.length;k++){
       if(f.shiftedWords[k]===1-f.member)bump('shiftedWordFits'+sh[k]);
       if(f.wrongFraming[k])bump('shiftedHeaderFits'+sh[k]);
     }
  }
  const k=f.h+':'+f.i,a=by.get(k)??[];a.push(f);by.set(k,a);
}
for(const a of by.values())for(let j=1;j<a.length;j++){
   const x=a[j-1],y=a[j];
   if(!x.header||!y.header||y.member===null)continue;
   bump('priorDifferentFrameTests');
   if(x.header.flag===1-y.member)bump('priorDifferentFrameFits');
}
const rawPrior=Buffer.from(JSON.stringify(dict0())+'\n');assert.equal(sha(rawPrior),'88c1862b4f4071ca8a97f1185c6c35eefee96b8d3d95edb772375e2aef503369');console.log(JSON.stringify({prior:sha(rawPrior),frames:proof}));
function dict0(){return {scope:{files:spec.files,frames:spec.frames,streams:by.size},counts:C,frames};}
