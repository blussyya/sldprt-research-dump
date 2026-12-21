const zlib=require("node:zlib"),codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
const rows=[];
for(const [h,q] of proof){
 const raw=fs.readFileSync(path.join(NET,h+'.sldprt'));assert(hash(raw)===h);
 const A=L.archive(raw), ord=A.names.filter(n=>/^(?:Contents\/)?(?:Config-0-)?Partition$/i.test(n));
 assert(q.sel.selected===0&&ord.length===1);
 const stream=A.read(ord[0]), part=P.sections(stream,0,codec);
 assert(!part.error&&part.out[0].kind==='partition');
 const bytes=Buffer.from(part.out[0].body), g=X.parse(bytes,true);
 assert(!g.error&&g.terminated&&g.consumed===g.total&&!g.header.littleEndian);
 const N=new Map(g.nodes.map(n=>[n.index,n])), B0=L.bodies(g), sp=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 function ptr(n,k){
  const s=sp.get(n.index+':'+n.name+'.'+k);assert(s?.kind==='p');
  const a=bytes.readInt16BE(s.start),v=a>0?a-1:bytes.readInt16BE(s.start+2)*32767-a-1;
  assert(a!==0&&s.end-s.start===(a>0?2:4)&&v===n.values[k]);return v;
 }
 function rawVec(n,k,w=3){
  const s=sp.get(n.index+':'+n.name+'.'+k),v=[n.values[k]].flat();
  assert(v.length===w&&s.end-s.start===8*w&&s.start>=n.start&&s.end<=n.end);
  return v.map((x,i)=>{assert(Number.isFinite(x)&&Object.is(x,bytes.readDoubleBE(s.start+i*8)));return exact(x);});
 }
 if(B0.length!==1||B0[0].type!=='solid'||B0[0].member!==1||B0[0].ambiguousMember){
  rows.push({h,code:q.code,status:'not one raw selected member-one solid'});continue;
 }
 const owner=B0[0].ptr, Edges=g.nodes.filter(x=>x.type===16&&ptr(x,'owner')===owner);
 const rings=[];
 for(const e of Edges){
  const c=N.get(ptr(e,'curve'));if(c?.name!=='CIRCLE')continue;
  const f=N.get(ptr(e,'fin')),p=N.get(ptr(f,'other'));
  assert(f.type===17&&p.type===17&&ptr(p,'other')===f.index&&[f,p].every(j=>ptr(j,'edge')===e.index));
  const centre=rawVec(c,'centre'), n=rawVec(c,'normal'), x=rawVec(c,'x_axis'),[r]=rawVec(c,'radius',1),unit=exact(1);
  const frame=[r>0n,norm(n)===unit*unit,norm(x)===unit*unit,dot(n,x)===0n];
  const sides=[]; const diffs=[];
  for(const j of [f,p]){
   const v=N.get(ptr(j,'vertex')),po=v?N.get(ptr(v,'point')):null;
   assert(!ptr(j,'vertex')||v.type===18&&ptr(v,'owner')===owner&&po.type===29&&ptr(po,'owner')===v.index);
   const l=N.get(ptr(j,'loop')),face=N.get(ptr(l,'face')),s=N.get(ptr(face,'surface'));
   assert(l.type===15&&face.type===14&&[N.get(ptr(face,'shell')),N.get(ptr(face,'front_shell'))].every(w=>w?.type===13&&(ptr(w,'body')===owner||N.get(ptr(w,'region'))?.values.body===owner)));
   const O=rawVec(s,'pvec');let native;
   if(s.name==='PLANE'){
    const axis=rawVec(s,'normal');
    native=[zero(cross(n,axis)),dot(subtract(centre,O),axis)===0n];
   }else if(s.name==='CYLINDER'){
    const axis=rawVec(s,'axis'),[R0]=rawVec(s,'radius',1);
    native=[zero(cross(n,axis)),zero(cross(subtract(centre,O),axis)),r===R0];
   }else native=null;
   let point=null;
   if(po){
    const k=subtract(rawVec(po,'pvec'),centre), rr=norm(k)-r*r;
    point=[sign(dot(k,n)),sign(rr)];diffs.push(k);
   }
   sides.push([j.index,l.index,face.index,s.index,s.name,native,v?.index??null,point,ptr(j,'curve')]);
  }
  rings.push({e:e.index,c:c.index,owner:ptr(c,'owner')===e.index,frame,sides,
              opposite:diffs.length===2?zero(diffs[0].map((x,i)=>x+diffs[1][i])):null});
 }
 rows.push({h,code:q.code,config:q.sel.selected,body:owner,streamSHA256:hash(stream),expandedSHA256:hash(bytes),rings,edges:Edges.length});
}
console.log(JSON.stringify(rows));
}
