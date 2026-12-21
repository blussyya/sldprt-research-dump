const targetsWanted=new Set(['BODY.attribute_chains','BODY.next','BODY.previous','REGION.frame']);
const residualBytes=fs.readFileSync(process.env.RESIDUAL);
assert.equal(sha(residualBytes),process.env.RESIDUAL_SHA);
const residual=new Map(residualBytes.toString().trimEnd().split('\n').map(s=>{
 const [h,i,j,r]=JSON.parse(s);
 return [key(h,i,j),r.filter(x=>targetsWanted.has(x[2]))];
}));
const roster=new Map(JSON.parse(fs.readFileSync(process.env.ROSTER)).frames.map(f=>[key(f.h,f.stream,f.frame),f]));
function inspect(xt,g,t,proof){
 const k=key(proof.h,t.stream,t.frame),rs=residual.get(k),old=roster.get(k);
 assert(rs&&old&&old.expandedDigest===proof.expandedDigest&&old.streamDigest===proof.streamDigest);
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const ii=g.spans.filter(s=>s.label==='node_index'),I=new Map(g.nodes.map((n,i)=>[n.index,ii[i]]));
 const index=new Map(g.spans.filter(s=>targetsWanted.has(s.label)).map(s=>[[s.start,s.end,s.label].join(':'),s]));
 assert(ii.length===g.nodes.length);
 function raw(a){
  if(a<0||a+2>xt.length)return null;
  const l=xt.readInt16BE(a);
  if(l>0)return [l-1,2];
  if(!l||a+4>xt.length)return null;
  const q=xt.readInt16BE(a+2);return q>0?[q*32767-l-1,4]:null;
 }
 function anchor(n,d=0){
  const j=I.get(n.index),r=raw(j.start+d);
  return n.start+d>=0&&xt.readInt16BE(n.start+d)===n.type&&r?.[0]===n.index&&r[1]===j.end-j.start;
 }
 function ptr(n,f){
  if(!n)return null;
  const s=S.get(n.index+':'+n.name+'.'+f);
  if(!s)return null;
  const r=raw(s.start);
  assert(anchor(n)&&s.kind==='p'&&s.start>=n.start&&s.end<=n.end&&r?.[0]===n.values[f]&&r[1]===s.end-s.start);
  return r[0];
 }
 const body=g.nodes.filter(n=>n.type===12);
 assert(body.length===1&&body[0].index===old.owner&&old.allLocal);
 const [b]=body, l=N.get(ptr(b,'attribute_chains')), block=N.get(ptr(l,'list_block'));
 assert(l?.type===70&&block?.type===74&&l.index===old.list&&block.index===old.block&&ptr(l,'owner')===b.index&&
       ptr(l,'finger_block')===block.index&&ptr(block,'next_block')===0);
 const [nn,pp]=['next','previous'].map(f=>ptr(b,f));
 const linked=[nn,pp].map(x=>x===null?'absent':x===0?'literalNull':N.has(x)?N.get(x).name:'unresolved');
 const accepted=[],refused=[];
 for(const [a,z,f,k] of rs){
   const s=index.get([a,z,f].join(':'));
   assert(s&&k==='p'&&s.kind==='p');
   const n=N.get(s.node),v=ptr(n,f.split('.')[1]);
   let role=null,why=null;
   if(f==='BODY.attribute_chains'){
     assert(n.index===b.index&&v===l.index);
     role='localBODY.ownTypedAttributeRosterRoot';
   }else if(f==='BODY.next'||f==='BODY.previous'){
     assert(n.index===b.index);
     if(v===0&&nn===0&&pp===0)role='localBODY.localIsolatedLiteralNull'+(f.endsWith('next')?'Next':'Previous');
     else why='notProvedIsolatedOrReciprocalChain';
   }else why='regionFrameRoleUnproved';
   if(!role){refused.push([a,z,f,v,why,n.index,v?N.get(v)?.name??null:null]);continue;}
   const shifts=[-4,-2,2,4].map(d=>{
      const a0=raw(a+d);return !!(a0?.[0]===v&&a0[1]===z-a&&anchor(n,d));
   });
   assert(!shifts.some(Boolean));
   accepted.push([a,z,f,v,role,n.index,shifts]);
 }
 const rf={absent:0,literalNull:0,nonnull:0};
 for(const n of g.nodes.filter(n=>n.type===19)){
   const p0=ptr(n,'frame');
   rf[p0===null?'absent':p0===0?'literalNull':'nonnull']++;
 }
 return {accepted,refused,regionFrameDeclarations:rf,bodyNeighbors:[nn,pp],bodyNeighborClasses:linked};
}
