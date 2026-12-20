'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,CHECK]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const sha=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
function inspect(xt,g,t,proof){
 const by=new Map(g.nodes.map(n=>[n.index,n])),spans=new Map(g.spans.map(r=>[r.node+':'+r.label,r]));
 const rr=[],C={};
 const span=(n,k)=>spans.get(n.index+':'+n.name+'.'+k);
 const scoped=new Set(g.nodes.filter(n=>n.name==='SURFACE_DATA').map(n=>n.index));
 const u64=(n,a)=>xt.readDoubleBE(a);
 const point=(n,key)=>{const p=span(n,key);assert(p);return p;};
 const equals=(a,b)=>Object.is(a,b);
 for(const c of g.nodes){
   if(c.name!=='B_SURFACE')continue;
   bump(C,'surfaces');
   const n=by.get(c.values.nurbs),d=by.get(c.values.data);
   if(n?.name!=='NURBS_SURF'||d?.name!=='SURFACE_DATA'){bump(C,'failedOwner');continue;}
   const data={};let good=true;
   for(const axis of ['u','v']){
      const v=n.values,degree=v[axis+'_degree'],nv=v['n_'+axis+'_vertices'],known=v['n_'+axis+'_knots'];
      const K=by.get(v[axis+'_knots']),M=by.get(v[axis+'_knot_mult']);
      if(K?.name!=='KNOT_SET'||M?.name!=='KNOT_MULT'||v[axis+'_periodic']){
         bump(C,axis+'NotOrdinary');good=false;continue;
      }
      assert(Number.isInteger(degree)&&degree>0&&Number.isInteger(nv)&&nv>degree);
      const ks=point(K,'knots'),ms=point(M,'mult'),k=K.values.knots,m=M.values.mult;
      assert(k.length===m.length&&k.length===known&&ks.end-ks.start===8*known&&ms.end-ms.start===2*known);
      assert(k.every((v,j)=>isFinite(v)&&Number.isFinite(v)&&equals(u64(K,ks.start+8*j),v)&&(!j||k[j-1]<v)));
      assert(m.every((v,j)=>Number.isInteger(v)&&v>0&&v<=degree+1&&xt.readInt16BE(ms.start+2*j)===v));
      const L=m.reduce((a,b)=>a+b,0);
      if(L!==nv+degree+1){bump(C,axis+'LengthRefused');good=false;continue;}
      let q=0;
      const positions=[];
      for(let j=0;j<m.length;j++){
          const z=q+m[j];for(const x of [degree,nv])if(q<=x&&x<z)positions.push(j);
          q=z;
      }
      assert(positions.length===2&&positions[0]<positions[1]);
      data[axis]={domain:positions.map(j=>k[j]),source:positions.map(j=>ks.start+8*j),
          type:[degree,nv,known],outer:[k[0],k.at(-1)],multiplicity:[m[0],m.at(-1)]};
   }
   if(!Object.keys(data).length)continue;scoped.delete(d.index);
   const parts=[];
   for(const axis of ['u','v'])for(const k of ['original','extended']){
      if(!data[axis])continue;
      const key=k+'_'+axis+'int';
      const p=span(d,key),w=d.values[key];
      assert(p&&p.end-p.start===16&&w?.length===2);
      const raw=[u64(d,p.start),u64(d,p.start+8)];
      assert(raw.every((x,i)=>equals(x===-3.14158e13?null:x,w[i])));
      const q=data[axis],other=data[axis==='u'?'v':'u'];
      const match=w.every((v,i)=>equals(v,q.domain[i]));
      const swapped=other?w.every((v,i)=>equals(v,other.domain[i])):null;
      const flipped=w.every((v,i)=>equals(v,q.domain[1-i]));
      const whole=w.every((v,i)=>equals(v,q.outer[i]));
      const shift=[-4,-2,2,4].flatMap(i=>p.start+i>=d.start&&p.end+i<=d.end?
            [[i,q.domain.every((v,j)=>equals(v,u64(d,p.start+i+8*j)))]]:[]);
      parts.push([key,p.start,p.end,q.source,match,swapped,flipped,whole,w.map(v=>v===null?'null':!Number.isFinite(v)?'notFinite':v===0?'zero':'finiteNonzero'),shift,q.type,q.multiplicity,w.map((v,i)=>v===null?null:Math.sign(v-q.domain[i])),w.every(Number.isFinite)&&w[0]<w[1]]);
   }
   rr.push({surface:c.index,data:d.index,parts,axisDomainsDistinct:data.u&&data.v?!data.u.domain.every((v,i)=>equals(v,data.v.domain[i])):null});
 }
 if(!rr.length&&!C.surfaces)return null;
 return {counts:C,unmatchedData:scoped.size,records:rr};
}
const rows=[],totals={};
const wanted=new Map(JSON.parse(fs.readFileSync(CHECK)).rows.filter(q=>q.group==='net').map(q=>[q.h,q]));
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=wanted.get(h);
 if(!q)continue;wanted.delete(h);
 const cfg=q.sel?.selected;
 if(cfg===null||cfg===undefined){bump(totals,'unselected');continue;}
 const A=L.archive(raw);assert.equal(A.code,q.code);
 const n=A.names.find(n=>{
    const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
    return m&&Number(m[1]??0)===cfg;
 });
 if(!n){bump(totals,'missingPartition');continue;}
 assert(/^(?:Contents\/)?(?:Config-\d+-)?Partition$/i.test(n));
 const stream=A.read(n),s=P.sections(stream,0,codec);
 if(s.error||!s.out?.length||s.out[0].kind!=='partition'){
   bump(totals,'unsupportedPartition');continue;
 }
 const f0=s.out[0],bytes=Buffer.from(f0.body),g=X.parse(bytes,true);
 if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian){
    bump(totals,'unsupportedTransmit');continue;
 }
 const meta={h,c:q.code,cfg,streamDigest:sha(stream),expandedDigest:sha(bytes),width:bytes.length};
 bump(totals,'complete');
 try{
   const d=inspect(bytes,g,meta,null);
   if(d)rows.push({...meta,...d});
 }catch(err){
   bump(totals,'surfaceGuardRejected');
   rows.push({...meta,refusal:String(err.message),records:[],unmatchedData:null,counts:{}});
 }
}
assert.equal(wanted.size,0);
console.log(JSON.stringify({totals,rows:rows.sort((a,b)=>a.h.localeCompare(b.h))}));
