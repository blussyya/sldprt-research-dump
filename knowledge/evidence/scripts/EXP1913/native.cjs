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
for(const [h,c,i,a,z,expected] of JSON.parse(fs.readFileSync(IN)).rows){
 const q=input.get(h)??[];q.push([c,i,a,z,expected]);input.set(h,q);
}
const ss=[-4,-2,2,4];
function prefix(b,z){
 if(z<0||z+40>b.length||!high(b.readUInt16LE(z)))return false;
 const a=b.readUInt32LE(z+2),v=b.readUInt32LE(z+6),k=b.readUInt32LE(z+10);
 return ((a===1&&v===0)||(a===0xffffffff&&v===0xffffffff))&&k>=1&&k<=4096&&b.subarray(z+22,z+38).equals(K)&&b.readUInt16LE(z+38)===0;
}
function identity(b,a){
 if(a<0||a+16>b.length||!high(b.readUInt16LE(a))||!high(b.readUInt16LE(a+4))||b.readUInt16LE(a+2)!==0||b.readUInt16LE(a+6)>=32767)return null;
 const owner=b.readUInt32LE(a+8),time=b.readUInt32LE(a+12);
 return owner>0&&owner<65536&&time>=700000000&&time<=2200000000?[owner,time,b.readUInt16LE(a+6)]:null;
}
function names(nodes,wanted){
 const N=new Map(nodes.map(n=>[n.index,n])),ret=new Map();
 for(const n of nodes){
   if(n.type!==81)continue;
   const def=N.get(n.values.definition),id=N.get(def?.values.identifier),type=id?.values.string;
   if(def?.type!==80||id?.type!==79||!['FACE_ID_2001','EDGE_ID_2001'].includes(type))continue;
   const o=N.get(n.values.owner),x=N.get(n.values.fields?.[2]),w=x?.values.values;
   if(o?.type!==(type==='FACE_ID_2001'?14:16)||x?.type!==82||!Array.isArray(w)||w.length<5)continue;
   const k=w[1]+':'+(w[2]>>>0);
   if(!wanted.has(k))continue;
   const a=ret.get(k)??[];a.push([type==='FACE_ID_2001'?'face':'edge',o.values.node_id??o.index,w[0],w.length-4,w[4]]);ret.set(k,a);
 }
 return ret;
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
 for(const [c,i,a,z,expected]of q){const v=groups.get(i)??[];v.push([c,a,z,expected]);groups.set(i,v);}
 for(const [i,s] of groups){
   const e=phys[i],m=/(?:^|\/)Config-(\d+)-ResolvedFeatures$/i.exec(e?.name??'');assert(m);
   const cfg=+m[1],b=read(e),dg=hash(b);
   const check=[],W=new Set();
   for(const [c,a,endpoint,expected] of s){
     let z=endpoint;
     if(z===null){
       if(a<16||a+60>b.length||expected!==null&&b.readUInt32LE(a-8)!==expected)throw Error("Net indexed left mismatch");
       const options=[8,12,16,20].map(k=>a+k).filter(j=>prefix(b,j));
       if(options.length!==1)continue;
       z=options[0];
     }
     const left=identity(b,a-16),right=identity(b,z+40),w=z-a;
     const rr={h,i,c,cfg,a,z,dg,width:w,guard:!!left&&prefix(b,z),following:!!right};
     out.push(rr);
     if(!rr.guard||![8,12,16,20].includes(w))continue;
     const v=b.readInt32LE(a);rr.nonzero=v!==0;
     if(v<=0||v>=65536)continue;
     const L=left.slice(0,2).join(':'),Q=right?.slice(0,2).join(':')??'none';W.add(L);W.add(Q);
     rr.localDocument=left[2]===0;rr.sameLeftRight=L===Q;
     rr.namedStates=0;rr.hits=[];rr.rightHits=0;rr.controls=[0,0,0,0];rr.competitors=0;rr.wider=0;
     check.push([rr,L,Q,v,ss.map(d=>b.readInt32LE(a+d))]);
   }
   if(!check.length)continue;
   const target=phys.find(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition'))??
     (cfg===0&&phys.filter(x=>/(?:^|\/)Config-\d+-ResolvedFeatures$/i.test(x.name)).length===1?
      phys.find(x=>/^(?:Contents\/)?Partition$/i.test(x.name)):null);
   if(!target)continue;
   const chain=P.sections(read(target),0,codec);
   if(chain.error)continue;
   const parts=[];
   function add(nodes,j,id){
     const rel=names(nodes,W);parts.push([j,id,rel]);
   }
   for(const [j,t] of chain.out.entries()){
     if(t.kind!=='partition')continue;
     const bytes=Buffer.from(t.body), V=XT.parse(bytes,true);
     if(V.error||!V.terminated||V.total!==V.consumed)continue;
     add(V.nodes,j,null);
     if(chain.out[j+1]?.kind!=='deltas')continue;
     const pending=[];
     const replay=delta(Buffer.from(chain.out[j+1].body),{bytes,parsed:V},XT,(g,live)=>pending.push([g.id,names([...live.values()],W)]));
     if(!replay.error&&!Object.keys(replay.mismatch??{}).length)for(const [id,r]of pending)parts.push([j,id,r]);
   }
   for(const [rr,L,Q,v,variants] of check){
     rr.states=parts.length;
     for(const [part,step,map] of parts){
       const a=map.get(L)??[],q=map.get(Q)??[];
       if(a.length)rr.namedStates++;
       if(q.some(x=>x[4]===v))rr.rightHits++;
       const hits=a.filter(x=>x[3]===1&&x[4]===v);
       if(a.some(x=>x[3]!==1&&x[4]===v))rr.wider++;
       if(a.some(x=>x[3]===1&&x[4]!==v))rr.competitors++;
       for(const [j,x]of variants.entries())if(a.some(q=>q[3]===1&&q[4]===x))rr.controls[j]++;
       if(hits.length)rr.hits.push([part,step,hits.map(x=>x.slice(0,4))]);
     }
   }
 }
}
assert.equal(input.size,0);
out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a);
console.log(JSON.stringify(out));
