'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,ROOT,IN,BASE]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const G=Buffer.from(P.GUID),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
/* physical OLE parent reader */
/* checked native frame decoder */

const spec=JSON.parse(fs.readFileSync(IN)),sha=b=>createHash('sha256').update(b).digest('hex');
const wanted=new Map(JSON.parse(fs.readFileSync(BASE)).tested.filter(q=>!q.priorExcluded&&!q.h.startsWith("db8a97e2")).map(q=>[q.h,q]));
const W=new Map(spec.rows.filter(q=>wanted.has(q[0])).map(q=>[q[0],q])), C={}, dirRows=[], tested=[];
const tag=['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','ENT_TIME_STAMP_2001','BODY_IN_LIGHTWEIGHT_PERM'];
const bump=k=>C[k]=(C[k]??0)+1;
function inspect(x,targets=[]){
 const g=X.parse(x,true);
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
   function geometry(owner,F){
     const analytic={PLANE:'pvec normal x_axis',CYLINDER:'pvec axis x_axis radius',
       CONE:'pvec axis x_axis radius sin_half_angle cos_half_angle',SPHERE:'centre axis x_axis radius',
       TORUS:'centre axis x_axis major_radius minor_radius'};
     function floats(n,k){
       const s=P0(n,k);assert(s&&['f','v'].includes(s.kind)&&s.start>=n.start&&s.end<=n.end);
       const v=[n.values[k]].flat(),b=[];
       assert.equal(s.end-s.start,8*v.length);
       for(let i=0;i<v.length;i++){
         const p=s.start+8*i,q=le?x.readDoubleLE(p):x.readDoubleBE(p);
         assert(Number.isFinite(q));assert(Object.is(q,v[i]));
         b.push(le?x.readBigUInt64LE(p):x.readBigUInt64BE(p));
       }
       return b;
     }
     function nullable(n,k){
       const s=P0(n,k);
       if(!s||!s.end||s.start===s.end)return undefined;
       if(n.values[k]===0){assert(s.end-s.start===2&&word(s.start)===1);return null;}
       const target=ptr(n,k);assert(target);return target;
     }
     function chain(head,next,prev,expected){
       const seen=new Set();let p=null,q=head;
       while(q){assert(expected.has(q)&&!seen.has(q));seen.add(q);
         if(prev)assert(!nullable(q,prev)?p===null:nullable(q,prev)===p);
         p=q;q=nullable(q,next);}
       return seen;
     }
     const regions=new Set(g.nodes.filter(n=>n.name==='REGION'&&ptr(n,'body')===owner));
     const shells=new Set(g.nodes.filter(n=>n.name==='SHELL'&&(ptr(n,'body')===owner||regions.has(ptr(n,'region')))));
     const Fset=new Set(F),Fwalk=new Set();
     for(const sh of shells)for(const [head,who,next,prev] of [['face','shell','next','previous'],['front_face','front_shell','next_front','previous_front']]){
       const expected=new Set(F.filter(n=>ptr(n,who)===sh)),seen=chain(nullable(sh,head),next,prev,expected);
       assert.equal(seen.size,expected.size);for(const n of seen)Fwalk.add(n);
     }
     assert.equal(Fset.size,Fwalk.size);
     const types={},literal={},surfaceSet=new Set(),sig=[];
     for(const f of F){
       const n=nullable(f,'surface');assert(n);
       assert(nullable(n,'owner')===f);
       assert.equal(nullable(f,'next_on_surface'),null);
       assert.equal(nullable(f,'previous_on_surface'),null);
       surfaceSet.add(n);
       types[n.name]=(types[n.name]??0)+1;
       const k=analytic[n.name];if(!k)continue;
       const t=k.split(' ').flatMap(f=>floats(n,f)).map(q=>q.toString(16));
       literal[n.name]=(literal[n.name]??0)+1;
       sig.push(JSON.stringify([n.name,t]));
     }
     const expected=new Set(g.nodes.filter(n=>n.name==='VERTEX'&&(ptr(n,'owner')===owner||shells.has(ptr(n,'owner')))));
     const vs=new Set();
     for(const n of [owner,...shells])for(const v of chain(nullable(n,'vertex'),'next','previous',expected))vs.add(v);
     assert.equal(vs.size,expected.size);
     const allPoints=new Set(),words=[];
     for(const v of vs){
       const p=nullable(v,'point');assert(p?.name==='POINT'&&nullable(p,'owner')===v&&!allPoints.has(p));
       allPoints.add(p);const a=floats(p,'pvec');assert.equal(a.length,3);words.push(a);
     }
     assert.equal(g.nodes.filter(n=>n.name==='POINT'&&vs.has(ptr(n,'owner'))).length,allPoints.size);
     // Decode finite binary64 to a shared integer grid of 2^-1074 m.
     const dyadic=w=>{
       const e=(w>>52n)&2047n,m=w&((1n<<52n)-1n);
       return ((e?((1n<<52n)|m)<<(e-1n):m))*(w>>63n?-1n:1n);
     };
     function distances(points){
     const sq=[];
     for(let i=0;i<points.length;i++)for(let j=0;j<i;j++){
       let s=points[i].reduce((sum,v,k)=>sum+(v-points[j][k])**2n,0n);
       let e=-2148;
       if(s){while(!(s&0xffffffffn)){s>>=32n;e+=32;}
         while(!(s&1n)){s>>=1n;e++;}}
       sq.push(e+':'+s.toString(16));
     }
     return sq.sort();
     }
     const points=words.map(a=>a.map(dyadic)),sq=distances(points);
     assert.deepEqual(sq,distances(points.toReversed().map(a=>a.map((v,k)=>v+(BigInt(k+1)<<1074n)))));
     const xyz=words.map(a=>a.map(q=>q.toString(16)).join(':')).sort();
     return {types,literal,surfaces:surfaceSet.size,vertices:vs.size,points:allPoints.size,sig:sig.sort(),sq,xyz};
   }

   const B=g.nodes.filter(n=>n.name==='BODY');
   const out=[];
   for(const owner of B){
   const attrs={};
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

   const F0=g.nodes.filter(n=>n.name==='FACE'&&['shell','front_shell'].some(k=>{
       const sh=ptr(n,k);
       return sh?.name==='SHELL'&&(ptr(sh,'body')===owner||ptr(ptr(sh,'region'),'body')===owner);
   }));
   out.push({id:owner.index,member:attrs[tag[3]]?.[0]??null,faces:F0.length,attrs,geo:targets.includes(owner.index)?geometry(owner,F0):undefined});
   }
   return {bodies:out,faces:g.nodes.filter(n=>n.name==='FACE').length};
}

function redact(a){
 return a.bodies.map(({attrs,geo,...z})=>({...z,witnesses:Object.fromEntries(Object.entries(attrs).map(([k,v])=>[k,v.slice(1)]))}));
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),r=W.get(h);
 if(!r)continue;W.delete(h);
 const [,c,cfg,priorFaces,priorRefused]=r;
 if(cfg===null){bump('noNumeric');continue;}
 bump('numeric');
 const ole=M.isOLE2(raw)?O.read(raw):null,dir=ole?ole.entries:M.readDirectory(raw);
 const e0=ole?compoundNames(raw,dir).filter(x=>x.e.type===2):dir.map(e=>({e,name:e.name}));
 const local=e0.filter(e=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(e.name));
 if(!local.length){bump('noExactLocal');continue;}
 assert.equal(local.length,1);
 bump('exactLocal');
 const p0=e0.filter(e=>{const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(e.name);return m&&Number(m[1]??0)===cfg;});
 dirRows.push({h,c,cfg,localSlot:e0.indexOf(local[0]),ordinarySlots:p0.map(e=>e0.indexOf(e)),priorFaces});
 if(!p0.length){bump('noOrdinary');continue;}
 if(p0.length>1){bump('ambiguousOrdinary');continue;}
 function read(q){
   const e=q.e;
   if(ole)return Buffer.from(ole.stream(e));
   const z0=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size,info:true});
   assert.equal(z0.engine.bytesWritten,e.compSize);assert.equal(z0.buffer.length,e.size);assert.equal(M.crc32(z0.buffer),e.crc);
   return z0.buffer;
 }
 const b=read(p0[0]);
 const firstEnd=b.length>=4?b.readUInt32LE(0)+4:0;
 const src=firstEnd>=24&&firstEnd<=b.length?P.sections(b.subarray(0,firstEnd),0,codec):{error:true};
 if(src.error||src.out[0]?.kind!=='partition'){bump('ordinaryEnvelopeRefused');continue;}
 const x=Buffer.from(src.out[0].body);
 const old=spec.primary[h];
 if(old)assert.deepEqual([cfg,e0.indexOf(p0[0]),sha(x)],old);
 const w=wanted.get(h);
 const keep=j=>j.local[0]===1||!w.joins.some(k=>k.local[0]===1)||h.startsWith('05d0b4c3');
 assert.deepEqual([cfg,e0.indexOf(p0[0]),sha(b),sha(x),firstEnd],[w.cfg,w.primary.slot,w.primary.stream,w.primary.expanded,w.primary.firstEnd]);
 const first=inspect(x,w.joins.map(j=>j.primary)),rated=first.bodies.filter(v=>v.member===1&&v.faces>0);
 if(!rated.length){bump('noOrdinaryMemberOneFaceBody');continue;}
 bump('ordinaryMemberOneFaceBody');
 const localBytes=read(local[0]),F=spec.frames[h]?.filter(([a])=>a.config===cfg);
 if(!F?.length){bump('noPinnedLocalFrames');continue;}
 const available=[];
 for(const [q,m]of F){
   assert.equal(e0.indexOf(local[0]),q.stream);
   assert.equal(sha(localBytes),q.streamDigest);
   const x=decode(localBytes,m);
   assert.equal(sha(x),q.expandedDigest);
   const selected=w.joins.filter(j=>keep(j)&&j.local[0]===q.frame).map(j=>j.local[1]);
   const v=inspect(x,selected);
   available.push({slot:q.stream,frame:q.frame,bytes:q.bytes,expanded:q.expandedDigest,bounds:q.offsets,body:v});
 }
 const localNonempty=available.some(f=>f.body.bodies.some(b=>b.faces>0));
 if(localNonempty)bump('bothNonemptyRaw');
 if(available.some(f=>f.body.bodies.some(b=>b.faces>0&&b.member===1)))bump('bothMemberOne');
 const joins=[];
 for(const a of rated)for(const f of available)for(const b of f.body.bodies){
    if(!b.faces)continue;
    const fields=tag.slice(0,3).map(k=>a.attrs[k]&&b.attrs[k]?a.attrs[k][0]===b.attrs[k][0]:null);
    let geo;
    if(keep({local:[f.frame,b.id]})) {
      const {sq:da,sig:sa,xyz:pa,...ga}=a.geo,{sq:db,sig:sb,xyz:pb,...gb}=b.geo;
      function intersection(l,r){
        let i=0,j=0,m=0;
        while(i<l.length&&j<r.length){
          if(l[i]===r[j]){i++;j++;m++;}
          else if(l[i]<r[j])i++;
          else j++;
        }
        return {ordinary:l.length,archived:r.length,common:m};
      }
      geo={ordinary:ga,archived:gb,planeWords:intersection(sa,sb),pointWords:intersection(pa,pb),
        pairSquaredDistances:intersection(da,db)};
    }
    joins.push({geo,primary:a.id,local:[f.frame,b.id],sameAtom:fields[0],sameModifier:fields[1],sameStamp:fields[2],
                membership:[a.member,b.member]});
 }
 assert.deepEqual(w.joins,joins.map(({geo,...j})=>j));
 assert.deepEqual(w.local,{slot:e0.indexOf(local[0]),stream:sha(localBytes),frames:available.map(({body,...f})=>({...f,bodies:redact(body)}))});
 tested.push({h,c,cfg,priorExcluded:h.startsWith('d0d61cde'),primary:{slot:e0.indexOf(p0[0]),stream:sha(b),expanded:sha(x),firstEnd,bodies:redact(first)},
              local:{slot:e0.indexOf(local[0]),stream:sha(localBytes),frames:available.map(({body,...f})=>({...f,bodies:redact(body)}))},joins});
}
assert.equal(W.size,0);
assert.equal(tested.length,4);
const pairs=tested.flatMap(q=>q.joins.filter(j=>j.geo).map(j=>[q.h,j.geo]));
assert.equal(pairs.length,5);
assert.equal(pairs.filter(([,g])=>Object.values(g.ordinary.types).reduce((a,b)=>a+b,0)===Object.values(g.archived.types).reduce((a,b)=>a+b,0)).length,4);
console.log(JSON.stringify({tested}));
