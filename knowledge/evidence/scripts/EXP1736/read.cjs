'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,SC,PRIOR]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const library=require(S+'/EXP1284/native_selection.cjs').library;
const sha=b=>createHash('sha256').update(b).digest('hex'), G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
const targets=new Map(),frames=[],counts={};
const key=(h,i,j)=>h+':'+i+':'+j;
const known=new Map(JSON.parse(fs.readFileSync(PRIOR)).frames.map(r=>[key(r.h,r.stream,r.frame),r]));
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

function gcd(a,b){while(b){const q=a%b;a=b;b=q;}return a<0n?-a:a;}
const F=(n,d=1n)=>{assert(d!==0n);if(d<0n){n=-n;d=-d;}const g=gcd(n,d);return[n/g,d/g];};
const add=(a,b)=>F(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
const sub=(a,b)=>F(a[0]*b[1]-b[0]*a[1],a[1]*b[1]);
const mul=(a,b)=>F(a[0]*b[0],a[1]*b[1]);
const div=(a,b)=>F(a[0]*b[1],a[1]*b[0]);
const cmp=(a,b)=>a[0]*b[1]-b[0]*a[1];
function dyadic(x){
 const b=Buffer.allocUnsafe(8);b.writeDoubleBE(x);
 const q=b.readBigUInt64BE(),exp=Number((q>>52n)&2047n);
 assert(exp!==2047);
 let n=(q&((1n<<52n)-1n))+(exp?1n<<52n:0n);
 if(q>>63n)n=-n;
 const e=exp?exp-1023-52:-1074;
 return e>=0?F(n<<BigInt(e)):F(n,1n<<BigInt(-e));
}
function evalSpline(C,K,p,t){
 let k=C.length-1;
 if(cmp(t,K[C.length])!==0n){
   for(k=p;k<C.length;k++)if(cmp(K[k],t)<=0n&&cmp(t,K[k+1])<0n)break;
   assert(k<C.length);
 }
 const Q=C.slice(k-p,k+1);
 for(let r=1;r<=p;r++)for(let j=p;j>=r;j--){
   const i=k-p+j,den=sub(K[i+p+1-r],K[i]);assert(den[0]>0n);
   const a=div(sub(t,K[i]),den);
   Q[j]=Q[j].map((v,m)=>add(mul(sub(F(1n),a),Q[j-1][m]),mul(a,v)));
 }
 let M=new Map([[k,F(1n)]]);
 for(let t0=1;t0<=p;t0++){
    const next=new Map();
    for(let i=k-t0;i<=k;i++){
      const a0=M.get(i),a1=M.get(i+1),den0=sub(K[i+t0],K[i]),den1=sub(K[i+t0+1],K[i+1]);
      const q0=!a0||den0[0]===0n?F(0n):div(mul(sub(t,K[i]),a0),den0);
      const q1=!a1||den1[0]===0n?F(0n):div(mul(sub(K[i+t0+1],t),a1),den1);
      next.set(i,add(q0,q1));
    }
    M=next;
 }
 const total=[...M.values()].reduce(add,F(0n));
 assert(cmp(total,F(1n))===0n);
 const independent=Q[p].map((_,j)=>[...M].reduce((v,[k,a])=>add(v,mul(a,C[k][j])),F(0n)));
 assert(Q[p].every((v,i)=>cmp(v,independent[i])===0n));
 return Q[p];
}
function seam(n,by,axis){
 const v=n.values,other=axis==='u'?'v':'u',axes={};
 const flat=by.get(v.bspline_vertices);assert(flat?.name==='BSPLINE_VERTICES');
 const nu=v.n_u_vertices,nv=v.n_v_vertices,D=v.vertex_dim,R=Boolean(v.rational);
 assert(flat.values.vertices.length===nu*nv*D);
 for(const a of [axis,other]){
    const k=by.get(v[a+'_knots']),m=by.get(v[a+'_knot_mult']),p=v[a+'_degree'],nc=v['n_'+a+'_vertices'];
    const K=k.values.knots.flatMap((n,i)=>Array(m.values.mult[i]).fill(dyadic(n)));
    assert(K.length===nc+p+1);
    axes[a]={K,p,nc};
 }
 const get=(j,k)=>{const i=axis==='u'?(j*nv+k)*D:(k*nv+j)*D;
     const x=flat.values.vertices.slice(i,i+D).map(dyadic);
     if(!R)x.push(F(1n));
     assert(x.length===4&&x[3][0]>0n);
     return x};
 const a=axes[axis],b=axes[other],endpoints=[[],[]];
 for(let j=0;j<b.nc;j++){
    const C=Array.from({length:a.nc},(_,k)=>get(k,j));
    endpoints[0].push(evalSpline(C,a.K,a.p,a.K[a.p]));
    endpoints[1].push(evalSpline(C,a.K,a.p,a.K[a.nc]));
 }
 const same=(x,y)=>x.every((v,i)=>cmp(v,y[i])===0n);
 const ratio=div(endpoints[1][0][3],endpoints[0][0][3]);
 const homogeneous= endpoints[1].filter((v,i)=>same(v,endpoints[0][i])).length;
 const commonScale=endpoints[1].filter((v,i)=>same(v,endpoints[0][i].map(x=>mul(ratio,x)))).length;
 const lo=b.K[b.p],span=sub(b.K[b.nc],lo),sample=[];
 for(const u of [0,1,2,3,4]){
    const t=add(lo,mul(span,F(BigInt(u),4n)));
    const p=endpoints.map(C=>evalSpline(C,b.K,b.p,t));
    sample.push(p[0].slice(0,3).every((v,j)=>cmp(mul(v,p[1][3]),mul(p[1][j],p[0][3]))===0n));
 }
 const derivativeLevels=[],derivativeBounds=[];
 for(const order of [1,2]){
    const ends=[[],[]];let valid=true;
    for(let j=0;j<b.nc;j++){
       let C=Array.from({length:a.nc},(_,k)=>get(k,j)),K=a.K,p=a.p;
       for(let der=0;der<order;der++){
          const V=[];
          for(let i=0;i<C.length-1;i++){
             const den=sub(K[i+p+1],K[i+1]);
             if(den[0]<=0n){valid=false;break;}
             V.push(C[i].map((u,k)=>mul(div(F(BigInt(p)),den),sub(C[i+1][k],u))));
          }
          if(!valid)break;
          C=V;K=K.slice(1,-1);p--;
       }
       if(!valid)break;
       ends[0].push(evalSpline(C,K,p,a.K[a.p]));
       ends[1].push(evalSpline(C,K,p,a.K[a.nc]));
    }
    derivativeBounds.push(valid?ends:null);
    derivativeLevels.push(valid?{order,columns:b.nc,homogeneous:ends[1].filter((v,i)=>same(v,ends[0][i])).length,
           commonScale:ends[1].filter((v,i)=>same(v,ends[0][i].map(x=>mul(ratio,x)))).length}:null);
 }
 const sampleDerivativeOrders=[];
 if(derivativeBounds.every(Boolean))for(const u of [0,1,2,3,4]){
    const t=add(lo,mul(span,F(BigInt(u),4n)));
    const positions=endpoints.map(C=>evalSpline(C,b.K,b.p,t));
    const derivatives=derivativeBounds.map(axis=>axis.map(C=>evalSpline(C,b.K,b.p,t)));
    const norm=(i,order)=>{
       const Q=positions[i],D=derivatives[0][i],DD=derivatives[1][i],w=Q[3],dw=D[3],ddw=DD[3];
       const w2=mul(w,w),w3=mul(w2,w);
       return Q.slice(0,3).map((x,j)=>{
         if(order===1)return div(sub(mul(D[j],w),mul(x,dw)),w2);
         return div(add(sub(sub(mul(DD[j],w2),mul(x,mul(w,ddw))),mul(F(2n),mul(D[j],mul(w,dw)))),mul(F(2n),mul(x,mul(dw,dw)))),w3);
       });
    };
    sampleDerivativeOrders.push([same(norm(0,1),norm(1,1)),same(norm(0,2),norm(1,2))]);
 }
 return {columns:b.nc,homogeneous,commonScale,sample,ratioOne:cmp(ratio,F(1n))===0n,derivativeLevels,sampleDerivativeOrders};
}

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
      const periodic=Boolean(v[axis+'_periodic']); if(periodic)bump(C,axis+'Periodic');
      if(K?.name!=='KNOT_SET'||M?.name!=='KNOT_MULT'){
         bump(C,axis+'NotOrdinary');good=false;continue;
      }
      assert(Number.isInteger(degree)&&degree>0&&Number.isInteger(nv)&&nv>degree);
      const ks=point(K,'knots'),ms=point(M,'mult'),k=K.values.knots,m=M.values.mult;
      assert(k.length===m.length&&k.length===known&&ks.end-ks.start===8*known&&ms.end-ms.start===2*known);
      assert(k.every((v,j)=>isFinite(v)&&Number.isFinite(v)&&equals(u64(K,ks.start+8*j),v)&&(!j||k[j-1]<v)));
      assert(m.every((v,j)=>Number.isInteger(v)&&v>0&&v<=degree+1&&xt.readInt16BE(ms.start+2*j)===v));
      const L=m.reduce((a,b)=>a+b,0);
      if(L!==nv+degree+1){bump(C,axis+'LengthRefused'+(periodic?'Periodic':''));good=false;continue;}
      let q=0;
      const positions=[];
      for(let j=0;j<m.length;j++){
          const z=q+m[j];for(const x of [degree,nv])if(q<=x&&x<z)positions.push(j);
          q=z;
      }
      assert(positions.length===2&&positions[0]<positions[1]);
      let wrap=null;
      if(periodic){
        const ct=by.get(v.bspline_vertices),vr=ct&&span(ct,'vertices');
        assert(ct?.name==='BSPLINE_VERTICES'&&vr);
        const dim=v.vertex_dim,nu=v.n_u_vertices,nvv=v.n_v_vertices;
        assert(vr.end-vr.start===8*dim*nu*nvv);
        const idx=(u,v)=>vr.start+8*dim*(u*nvv+v);
        const step=nv-degree,full=[];
        for(let j=0;j<m.length;j++)for(let z=0;z<m[j];z++)full.push(ks.start+8*j);
        const exact=at=>{
           const raw=xt.readBigUInt64BE(at);
           const se=Number((raw>>52n)&2047n);
           assert(se!==2047);
           const frac=raw&((1n<<52n)-1n);
           const n=se===0?frac:frac+(1n<<52n);
           return [(raw>>63n)?-n:n,se===0?-1074:se-1023-52];
        };
        function equalPeriod(ix,iy){
           const q=[exact(iy),exact(ix),exact(full[nv]),exact(full[degree])];
           const k0=Math.min(...q.map(x=>x[1]));
           const units=q.map(([n,e])=>n<<BigInt(e-k0));
           return units[0]-units[1]===units[2]-units[3];
        }
        const pairCounts=[0,0]; const poleCounts=[0,0];let weightFail=0;
        for(let j=0;j+step<full.length;j++){pairCounts[0]++;pairCounts[1]+=equalPeriod(full[j],full[j+step]);}
        if(v.rational)for(let j=0;j<nu*nvv;j++)weightFail+=!(xt.readDoubleBE(vr.start+8*(j*dim+dim-1))>0);
        for(let j=0;j<degree;j++)for(let k=0;k<(axis==='u'?nvv:nu);k++){
           const p=axis==='u'?idx(j,k):idx(k,j),q=axis==='u'?idx(j+step,k):idx(k,j+step);
           poleCounts[0]++;
           poleCounts[1]+=xt.subarray(p,p+8*dim).equals(xt.subarray(q,q+8*dim));
        }
        wrap={ctrl:ct.index,step,degree,pairCounts,poleCounts,weightFail,rational:Boolean(v.rational)};
        if(!weightFail)wrap.boundary=seam(n,by,axis);
      }
      data[axis]={periodic,domain:positions.map(j=>k[j]),source:positions.map(j=>ks.start+8*j),
          type:[degree,nv,known],outer:[k[0],k.at(-1)],multiplicity:[m[0],m.at(-1)],wrap};
   }
   if(!good)continue;scoped.delete(d.index);
   if(!Object.values(data).some(x=>x.periodic))continue;
   const parts=[];
   for(const axis of ['u','v'])for(const k of ['original','extended']){
      const key=k+'_'+axis+'int';
      const p=span(d,key),w=d.values[key];
      assert(p&&p.end-p.start===16&&w?.length===2);
      const raw=[u64(d,p.start),u64(d,p.start+8)];
      assert(raw.every((x,i)=>equals(x===-3.14158e13?null:x,w[i])));
      const q=data[axis],other=data[axis==='u'?'v':'u'];
      const match=w.every((v,i)=>equals(v,q.domain[i]));
      const swapped=w.every((v,i)=>equals(v,other.domain[i]));
      const flipped=w.every((v,i)=>equals(v,q.domain[1-i]));
      const whole=w.every((v,i)=>equals(v,q.outer[i]));
      const shift=[-4,-2,2,4].flatMap(i=>p.start+i>=d.start&&p.end+i<=d.end?
            [[i,q.domain.every((v,j)=>equals(v,u64(d,p.start+i+8*j)))]]:[]);
      parts.push([key,p.start,p.end,q.source,match,swapped,flipped,whole,w.map(v=>v===null?'null':!Number.isFinite(v)?'notFinite':v===0?'zero':'finiteNonzero'),shift,q.type,q.multiplicity,q.periodic,w.map((v,i)=>v===null?null:Math.sign(v-q.domain[i])),w.every(Number.isFinite)&&w[0]<w[1]]);
   }
   const own=by.get(c.values.owner),hook=own?.name==='FACE'&&own.values.surface===c.index;
   const owners=[];
   if(hook)for(const ptr of [own.values.shell,own.values.front_shell]){
      const sh=by.get(ptr);if(sh?.name!=='SHELL')continue;
      const reg=by.get(sh.values.region);
      const body=by.get(sh.values.body||reg?.values.body);
      if(body?.name==='BODY')owners.push(body.index);
   }
   rr.push({surface:c.index,data:d.index,faceOwner:hook?own.index:null,bodyOwners:[...new Set(owners)].sort((a,b)=>a-b),wrap:[data.u?.wrap??null,data.v?.wrap??null],parts,axisDomainsDistinct:!data.u.domain.every((v,i)=>equals(v,data.v.domain[i]))});
 }
 if(!rr.length&&!C.surfaces)return null;
 return {counts:C,unmatchedData:scoped.size,records:rr};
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
    const expected=known.get(key(h,t.stream,t.frame));
    assert(expected?.expandedDigest===proof.expandedDigest&&expected?.streamDigest===proof.streamDigest);
    const data=inspect(xt,g,t,proof);
    if(data)frames.push({...proof,...data});
  }
}
assert(targets.size===0&&counts.verifiedFrames===289);
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
console.log(JSON.stringify(frames));
