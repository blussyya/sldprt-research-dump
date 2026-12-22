'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,ROOT,IN]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const G=Buffer.from(P.GUID),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
/* physical OLE parent reader */
/* checked native frame decoder */
const spec=JSON.parse(fs.readFileSync(IN)),sha=b=>createHash('sha256').update(b).digest('hex');
const wanted=spec.sameFileMultiple[0],frames=[];
const tag=['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','ENT_TIME_STAMP_2001','BODY_IN_LIGHTWEIGHT_PERM'];
const geometryTypes=new Set(['LINE','CIRCLE','ELLIPSE','PLANE','CYLINDER','CONE','TORUS','SPHERE','POINT','BSPLINE_VERTICES','KNOT_SET','SPUN_SURF','SWEPT_SURF']);
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f));
 if(sha(raw)!==wanted)continue;
 const ole=M.isOLE2(raw)?O.read(raw):null, dir=ole?ole.entries:M.readDirectory(raw);
 const entries=ole?compoundNames(raw,dir).filter(x=>x.e.type===2):dir.map(e=>({e,name:e.name}));
 const archive=new Map();
 for(const [r,s]of spec.scopes){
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
   const S=new Map();
   for(const p of g.spans){
      const n=N.get(p.node);
      if(!n||!geometryTypes.has(n.name)||!['f','v'].includes(p.kind)||p.end<=p.start)continue;
      assert(p.start>=n.start&&p.end<=n.end);
      const key=n.name+'|'+p.label,known=S.get(key)??[];
      known.push(sha(x.subarray(p.start,p.end)));S.set(key,known);
   }
   frames.push({h:r.h,i:r.stream,j:r.frame,c:r.code,cfg:r.config,streamDigest:r.streamDigest,
                expandedDigest:r.expandedDigest,bounds:r.offsets,owner:owner.index,faces:F0.length,member:attrs[tag[3]]?.[0]??null,
                attrs,geo:S});
 }
 break;
}
assert.equal(frames.length,6);
const A=frames.filter(r=>r.cfg===0),B=frames.filter(r=>r.cfg===1);
const pairs=[];let differentAtoms=0,priorExcluded=0;
for(const a of A)for(const b of B){
 const match=i=>a.attrs[tag[i]]&&b.attrs[tag[i]]&&a.attrs[tag[i]][0]===b.attrs[tag[i]][0];
 if(!match(0)){differentAtoms++;continue;}
 if(a.attrs[tag[0]][0]===107){priorExcluded++;continue;}
 const keys=[...new Set([...a.geo.keys(),...b.geo.keys()])].sort();
 const kinds=keys.map(k=>{
    const l=a.geo.get(k)??[],r=b.geo.get(k)??[];
    return [k,l.length,r.length,JSON.stringify(l)===JSON.stringify(r),
            JSON.stringify([...l].sort())===JSON.stringify([...r].sort())];
 });
 pairs.push({a:[a.i,a.j,a.cfg],b:[b.i,b.j,b.cfg],sameModifier:!!match(1),sameStamp:!!match(2),
             sameMember:a.member===b.member,faces:[a.faces,b.faces],sameFrame:a.expandedDigest===b.expandedDigest,
             typedWordComparisons:kinds});
}
assert(differentAtoms===6&&priorExcluded===1&&pairs.length===2);
console.log(JSON.stringify({scope:{files:spec.files,frames:spec.frames,multipleConfigFiles:1,openedFrames:frames.length},
 differentAtoms,priorExcluded,
 frames:frames.map(({geo,attrs,...r})=>({...r,witnesses:Object.fromEntries(Object.entries(attrs).map(([k,v])=>[k,v.slice(1)]))})),
 pairs}));
