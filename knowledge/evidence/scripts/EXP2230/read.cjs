'use strict';
const fs=require('node:fs'),path=require('node:path'),a=require('node:assert/strict'),z=require('node:zlib');
const hash=b=>require('node:crypto').createHash('sha256').update(b).digest('hex');
const [R,S,manifest]=process.argv.slice(2).map(x=>path.resolve(x)), D=path.dirname(manifest);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const codec={inflate:b=>z.inflateSync(b,{maxOutputLength:64<<20}),inflateRaw:b=>z.inflateRawSync(b,{maxOutputLength:64<<20})};
for(const q of JSON.parse(fs.readFileSync(manifest)).controls){
 const raw=fs.readFileSync(path.join(D,q.file));a.equal(hash(raw),q.sha256);a.equal(raw.length,q.size);
 const A=L.archive(raw),result={h:q.sha256,code:A?.code??null};const emit=()=>console.log(JSON.stringify(result));
 if(A?.code!==18000){result.status='otherCode';emit();continue;}
 const names=A.names.filter(n=>/^(?:Contents\/)?(?:Config-\d+-)?Partition$/i.test(n));
 if(names.length!==1){result.status='ordinaryPartitionNotUnique';result.count=names.length;emit();continue;}
 const stream=A.read(names[0]),p=P.sections(stream,0,codec);
 if(p.error||p.out[0]?.kind!=='partition'){result.status='primaryUnavailable';emit();continue;}
 const bytes=Buffer.from(p.out[0].body),G=X.parse(bytes,true);
 if(G.error||!G.terminated||G.consumed!==G.total||G.header.littleEndian){result.status='transmitRefused';emit();continue;}
 const member=L.bodies(G).filter(b=>b.member===1&&b.type==='solid');
 if(member.length!==1){result.status='notOneExplicitSolid';result.members=member.length;emit();continue;}
 const N=new Map(G.nodes.map(n=>[n.index,n])), B=N.get(member[0].ptr);
 const ref=(n,k)=>N.get(n?.values[k]),faces=G.nodes.filter(n=>n.name==='FACE'&& (ref(ref(ref(n,'shell'),'region'),'body')??ref(ref(n,'shell'),'body'))===B);
 const edges=G.nodes.filter(n=>n.name==='EDGE'&&ref(n,'owner')===B);
 const spans=new Map(G.spans.filter(q=>q.node!==undefined).map(q=>[q.node+':'+q.label,q]));
 const saved=(n,k)=>{const q=spans.get(n.index+':'+n.name+'.'+k);a(q&&q.start>=n.start&&q.end<=n.end&&(q.end-q.start)%8===0);
  return Array.from({length:(q.end-q.start)/8},(_,i)=>bytes.subarray(q.start+i*8,q.start+i*8+8).toString('hex'));};
 const support={PLANE:['pvec','normal'],LINE:['pvec','direction'],CIRCLE:['centre','normal','x_axis','radius'],CYLINDER:['pvec','axis','x_axis','radius']};
 const describe=n=>n?{id:n.index,type:n.name,words:(support[n.name]??[]).map(k=>saved(n,k))}:null;
 const R0=[];
 for(const e of edges){
  const c=ref(e,'curve'),f=ref(e,'fin'),o=ref(f,'other'),vv=[ref(f,'vertex'),ref(o,'vertex')];
  const rr={id:e.index,curve:describe(c),guard:false};
  R0.push(rr);
  if(!c||ref(c,'owner')!==e||f?.name!=='FIN'||o?.name!=='FIN'||f===o||ref(o,'other')!==f||
      ref(f,'edge')!==e||ref(o,'edge')!==e||f.values.sense===o.values.sense||f.values.curve||o.values.curve||
      vv[0]===vv[1]||vv.some(v=>v?.name!=='VERTEX'||ref(v,'owner')!==B||ref(v,'point')?.name!=='POINT'||ref(ref(v,'point'),'owner')!==v))continue;
  const loops=[ref(f,'loop'),ref(o,'loop')],ff=loops.map(l=>ref(l,'face'));
  if(loops.some(l=>l?.name!=='LOOP')||ff.some((x,j)=>!faces.includes(x)||ref(ref(ref([f,o][j],'forward'),'other'),'vertex')!==vv[j]))continue;
  rr.guard=true;rr.points=vv.map(v=>saved(ref(v,'point'),'pvec'));rr.supports=ff.map(x=>describe(ref(x,'surface')));
 }
 Object.assign(result,{status:'boundedPrimary',config:Number(/Config-(\d+)/i.exec(names[0])?.[1]??0),
     streamDigest:hash(stream),nativeDigest:hash(bytes),body:B.index,faces:faces.length,edges:edges.length,
     vertices:G.nodes.filter(n=>n.name==='VERTEX'&&ref(n,'owner')===B).length,rows:R0});
 emit();
}
