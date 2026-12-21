'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,IN]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),XT=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const hash=b=>createHash('sha256').update(b).digest('hex');
const codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
const K=Buffer.alloc(16);K.writeDoubleLE(1e100);K.writeDoubleLE(1e100,8);
const high=t=>0x8000<=t&&t<65535;
const input=new Map(),out=[];
for(const q of JSON.parse(fs.readFileSync(IN)).rows){
 const v=input.get(q.h)??[];v.push(q);input.set(q.h,v);
}
const ss=[-4,-2,2,4];
function rosters(nodes,wanted){
 const N=new Map(nodes.map(n=>[n.index,n])),out=new Map(),typed=new Map();
 function add(m,k,n){if(!m.has(k))m.set(k,new Set());m.get(k).add(n);}
 for(const n of nodes)if([14,16,18].includes(n.type)){
   add(typed,n.name+'.index',n.index);
   if(Number.isInteger(n.values.node_id))add(typed,n.name+'.nodeId',n.values.node_id);
 }
 for(const n of nodes){
   if(n.type!==81)continue;
   const def=N.get(n.values.definition),id=N.get(def?.values.identifier),type=id?.values.string;
   if(def?.type!==80||id?.type!==79||!['FACE_ID_2001','EDGE_ID_2001'].includes(type))continue;
   const o=N.get(n.values.owner),x=N.get(n.values.fields?.[2]),w=x?.values.values;
   if(o?.type!==(type==='FACE_ID_2001'?14:16)||x?.type!==82||!Array.isArray(w)||w.length<4)continue;
   const k=w[1]+':'+(w[2]>>>0);
   if(!wanted.has(k))continue;
   const a=out.get(k)??new Map();out.set(k,a);
   add(a,o.name+'.index',o.index);
   if(Number.isInteger(o.values.node_id))add(a,o.name+'.nodeId',o.values.node_id);
   if(w.length===5)add(a,o.name+'.singleLeaf',w[4]);
 }
 return {out,typed};
}
function test(lists,m){
 const o={member:[[],[],[]],exact:[[],[],[]]};
 const views=[...lists,[...lists[0],...lists[1]]];
 for(const [i,a]of views.entries())for(const [key,v]of m){
    if(a.every(x=>v.has(x))){
      o.member[i].push(key);
      if(v.size===a.length)o.exact[i].push(key);
    }
 }
 return o;
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const data=fs.readFileSync(path.join(ROOT,f)),h=hash(data),q=input.get(h);
 if(!q)continue;
 input.delete(h);
 const ole=Z.isOLE2(data)?O.read(data):null,phys=ole?ole.entries.filter(x=>x.type===2):Z.readDirectory(data);
 const safe=/^(?:(?:Contents\/)?Config-\d+-(?:ResolvedFeatures|Partition)|(?:Contents\/)?Partition)$/i;
 function read(e){
   assert(e&&safe.test(e.name));
   if(ole)return Buffer.from(ole.stream(e));
   const b=zlib.inflateRawSync(data.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
   assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;
 }
 const groups=new Map();
 for(const r of q){const v=groups.get(r.i)??[];v.push(r);groups.set(r.i,v);}
 for(const [i,s] of groups){
   const e=phys[i],m=/(?:^|\/)Config-(\d+)-ResolvedFeatures$/i.exec(e?.name??'');assert(m);
   const cfg=+m[1],b=read(e),dg=hash(b);
   const check=[],W=new Set();
   for(const r of s){
     assert.equal(cfg,r.scope);assert.equal(dg,r.rfSHA256);assert.equal(r.candidates.length,1);
     const [x,y,p,q,e0,e1,n0,n1,shifts]=r.candidates[0],a=r.a,z=r.z;
     assert(a<=x&&x+32<=y&&y+32<=z&&b.subarray(x,x+32).equals(b.subarray(y,y+32))&&!shifts);
     const H=a-16, id=b.readUInt32LE(a-8), stamp=b.readUInt32LE(a-4),dt=b.readUInt16LE(a-10);
     const local=H>=0&&high(b.readUInt16LE(H))&&b.readUInt16LE(H+2)===0&&high(b.readUInt16LE(H+4))&&dt<32768&&id>0&&id<65536&&stamp>=700000000&&stamp<=2200000000;
     const lists=[Array.from({length:n0},(_,j)=>b.readUInt16LE(p+38+2*j)).filter(Boolean),
                  Array.from({length:n1},(_,j)=>b.readUInt16LE(q+38+2*j)).filter(Boolean)];
     const docKey=id+':'+stamp; if(local)W.add(docKey);
     const rr={h,i,c:r.c,cfg,a,z,dg,listOffsets:[p+38,q+38],nonzeroCounts:lists.map(v=>v.length),localLink:local,documentZero:dt===0};
     const positional=[-4,-2,2,4].map(d=>[[p,n0],[q,n1]].map(([k,n])=>
       Array.from({length:n},(_,j)=>b.readUInt16LE(k+38+2*j+d)).filter(Boolean)));
     out.push(rr); check.push([rr,docKey,lists,positional]);
   }
   const target=phys.find(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition'))??
     (cfg===0&&phys.filter(x=>/(?:^|\/)Config-\d+-ResolvedFeatures$/i.test(x.name)).length===1?
      phys.find(x=>/^(?:Contents\/)?Partition$/i.test(x.name)):null);
   if(!target)continue;
   const chain=P.sections(read(target),0,codec);
   if(chain.error)continue;
   const parts=[];
   function add(nodes,j,id){
     parts.push([j,id,rosters(nodes,W)]);
   }
   for(const [j,t] of chain.out.entries()){
     if(t.kind!=='partition')continue;
     const bytes=Buffer.from(t.body),V=XT.parse(bytes,true);
     if(V.error||!V.terminated||V.total!==V.consumed)continue;
     add(V.nodes,j,null);
     if(chain.out[j+1]?.kind!=='deltas')continue;
     const pending=[];
     const replay=delta(Buffer.from(chain.out[j+1].body),{bytes,parsed:V},XT,(g,live)=>pending.push([g.id,rosters([...live.values()],W)]));
     if(!replay.error&&!Object.keys(replay.mismatch??{}).length)for(const [id,roster]of pending)parts.push([j,id,roster]);
   }
   for(const [rr,key,lists,positional]of check){
     rr.states=parts.length;rr.namedStates=0;rr.named=[];rr.broad=[];rr.shiftControls={};rr.positionControls=[0,0,0,0];rr.positiveControls=0;rr.partial=[false,false];
     for(const [j,id,{out,typed}] of parts){
       const owned=out.get(key);if(owned?.size)rr.namedStates++;
       const a=test(lists,owned??new Map()),b=test(lists,typed);
       if(a.member.some(q=>q.length))rr.named.push([j,id,a]);
       if(b.member.some(q=>q.length))rr.broad.push([j,id,b]);
       for(const [ix,a]of lists.entries())if([...typed.values(),...(owned?.values()??[])].some(set=>a.some(x=>set.has(x))))rr.partial[ix]=true;
       for(const [ix,L] of positional.entries())if(L.every(x=>x.length)){
         const x=test(L,typed),y=test(L,owned??new Map());
         rr.positionControls[ix]+=+(x.member.some(t=>t.length)||y.member.some(t=>t.length));
       }
       for(const [name,roster]of typed)if(roster.size>=3){
         const [a,b,c]=[...roster].slice(0,3);
         const ctr=test([[a],[b,c]],typed);
         assert(ctr.member.every(x=>x.includes(name)));
         rr.positiveControls++;
         break;
       }

       for(const d of [-2,-1,1,2]){
         const u=test(lists.map(v=>v.map(x=>x+d)),owned??new Map());
         const w=test(lists.map(v=>v.map(x=>x+d)),typed);
         rr.shiftControls[d]=(rr.shiftControls[d]??0)+u.member.filter(x=>x.length).length+w.member.filter(x=>x.length).length;
       }
     }
   }
 }
}
assert.equal(input.size,0);
out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a);
console.log(JSON.stringify(out));
