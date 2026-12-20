'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,INPUT]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {inflateSync,inflateRawSync}=require('node:zlib');
const W=new Map(JSON.parse(fs.readFileSync(INPUT)).filter(q=>q.pair[0].supports.every(x=>x.contains)&&q.pair[0].planeIntersection?.normalsIndependent).map(q=>[q.file,q]));
const sha=b=>createHash('sha256').update(b).digest('hex');
const bits=Buffer.alloc(8),mask=(1n<<52n)-1n;
function exact(x){
 bits.writeDoubleLE(x);
 const b=bits.readBigUInt64LE(),e=Number((b>>52n)&2047n),mantissa=b&mask;
 const v=e?((mantissa|(1n<<52n))<<BigInt(e-1)):mantissa;
 return b>>63n?-v:v;
}
const vec=x=>x?.length===3&&x.every(Number.isFinite)?Array.from(x,exact):null;
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0n);
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const zero=x=>x.every(v=>v===0n),sgn=x=>x>0n?1:x<0n?-1:0,orientation=x=>x==='+'?1:x==='-'?-1:0;
const orient=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const ordered=(a,b,x)=>(a<=x&&x<=b)||(b<=x&&x<=a);
const contains=(a,b,c)=>orient(a,b,c)===0n&&ordered(a[0],b[0],c[0])&&ordered(a[1],b[1],c[1]);
function intersects(a,b,c,d){
 const u=sgn(orient(a,b,c)),v=sgn(orient(a,b,d)),m=sgn(orient(c,d,a)),n=sgn(orient(c,d,b));
 return u*v<0&&m*n<0||contains(a,b,c)||contains(a,b,d)||contains(c,d,a)||contains(c,d,b);
}
function polygon(N,body,face,support,shared,other){
 const loops=[],seen=new Set();
 for(let q=face.values.loop;q;){
  const l=N.get(q);
  if(l?.name!=='LOOP'||l.values.face!==face.index||seen.has(q))return {face:face.index,reason:'bad loop chain'};
  seen.add(q);
  const count={},fseen=new Set();let j=l.values.fin,carrier=false;
  do{
   const f=N.get(j),e=N.get(f?.values.edge),v=N.get(f?.values.vertex),t=N.get(f?.values.other);
   if(f?.name!=='FIN'||f.values.loop!==q||fseen.has(j))break;
   fseen.add(j);
   const x=N.get(e?.values.curve), k=x?.name??'none';
   const key=[k,Boolean(v),Boolean(t),Boolean(f.values.curve)].join(':');
   count[key]=(count[key]??0)+1;carrier ||= e?.index===shared;
   j=f.values.forward;
  }while(j&&j!==l.values.fin);
  loops.push({loop:q,count,carrier,closed:j===l.values.fin});
  q=l.values.next;
 }
 return {face:face.index,loops};
}
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=W.get(h);if(!q)continue;W.delete(h);
 const A=L.archive(raw),part=A.exact('Config-'+q.config+'-Partition')??(q.config===0?A.exact('Partition'):null);
 const sections=P.sections(A.read(part),0,{inflate:inflateSync,inflateRaw:inflateRawSync});assert(!sections.error);
 const data=sections.out.find(x=>x.kind==='partition'),parsed=X.parse(Buffer.from(data.body),true);
 assert(!parsed.error&&parsed.terminated&&parsed.consumed===parsed.total);
 const N=new Map(parsed.nodes.map(n=>[n.index,n])),proof=q.pair[0],p=proof.supports;
 assert.equal(proof.state,'base');assert.equal(L.bodies(parsed).find(x=>x.ptr===proof.body)?.member,1);
 const a=polygon(N,proof.body,N.get(p[0].face),N.get(p[0].support),proof.edge,N.get(p[1].support));
 const b=polygon(N,proof.body,N.get(p[1].face),N.get(p[1].support),proof.edge,N.get(p[0].support));
 const reverse=!!(a.endpoints&&b.endpoints&&a.endpoints[0]===b.endpoints[1]&&a.endpoints[1]===b.endpoints[0]);
 out.push({file:h,config:q.config,code:q.code,edge:proof.edge,faces:[a,b],reverse,
           exactFiniteSharedBoundary:reverse&&a.onlySharedSegment&&b.onlySharedSegment&&a.windingAgreement&&b.windingAgreement});
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file))));
