function maps(parsed,N){
 const H=new Set(parsed.hidden??[]);
 let next=parsed.nodes.reduce((m,n)=>Math.max(m,n.values?.node_id??0),0)+1;
 const M=[];
 for(const t of [14,16,18]){
  const owner=n=>t===14?(N.get(n.values.shell)?.values.body||N.get(n.values.front_shell)?.values.body):n.values.owner;
  const seen=new Set(),F=new Map();
  for(const n of parsed.nodes.filter(n=>n.type===t).sort((a,b)=>H.has(owner(a))-H.has(owner(b))||a.index-b.index)){
   const id=seen.has(n.values.node_id)?next++:n.values.node_id;seen.add(n.values.node_id);
   if(!H.has(owner(n))) F.set(id,n);
  }
  M.push(F);
 }
 return M;
}
const BITS=Buffer.alloc(8), mask=(1n<<52n)-1n;
function exact(x){
 assert(Number.isFinite(x)); BITS.writeDoubleLE(x);
 const bits=BITS.readBigUInt64LE(),e=Number((bits>>52n)&2047n);
 const n=e?((bits&mask)|(1n<<52n))<<BigInt(e-1):(bits&mask);
 return (bits>>63n)?-n:n;
}
const vec=x=>x.map(exact);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n);
const sign=x=>x>0?1:x<0?-1:0, sense=x=>{assert(x==='+'||x==='-');return x==='+'?1:-1;};
const eq=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);

const baseline=JSON.parse(fs.readFileSync(process.env.BASE));
const targets=new Map(baseline.map(p=>[p.h,new Set(p.rows.filter(r=>r.status==='partial or multiple circular FINs').map(r=>r.face))]));
assert.equal([...targets.values()].reduce((n,q)=>n+q.size,0),1373);
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const zero=v=>v.every(x=>x===0n);
function check(f,M,N,F,E,V){
 const a=F.get(f.id),g=a?.values,p=N.get(g?.surface),A=vec(p?.values.normal??[]),O=vec(p?.values.pvec??[]);
 const flaws=new Set(),loops=[],visited=new Set(),seenLoop=new Set(),seenEdge=new Set();
 const bad=(status)=>({face:f.id,status});
 if(a?.name!=='FACE'||p?.name!=='PLANE'||p.values.node_id!==f.surface.node)return bad('raw face or plane binding');
 const direction=sense(g.sense)*sense(p.values.sense),pu=vec(p.values.x_axis);
 if((direction===1)!==f.sameSense)return bad('raw face orientation mismatch');
 if(zero(A)||zero(pu)||dot(A,pu)!==0n)flaws.add('plane frame');
 const owner=N.get(g.shell||g.front_shell)?.values.body;
 if(!owner||N.get(owner)?.name!=='BODY'||owner!==f.body)return bad('raw FACE BODY binding');
 let link=g.loop,i=0;
 while(link){
  const L=N.get(link),loop=f.loops[i++],chain=[],vs=new Set(),coordinates=new Set();
  if(!loop||seenLoop.has(link)||L?.name!=='LOOP'||L.values.face!==a.index)return bad('raw LOOP ownership');
  seenLoop.add(link);
  let next=L.values.fin,first=null,last=null,j=0;
  const directions=[],types={line:0,arc:0,ring:0};
  do{
   const fin=N.get(next),co=loop.coedges[j++],e=M.edges.get(co?.edge),edge=E.get(e?.id);
   const peer=N.get(fin?.values.other),right=N.get(fin?.values.forward),left=N.get(fin?.values.backward);
   const peerFace=N.get(N.get(peer?.values.loop)?.values.face),plus=N.get(edge?.values.fin);
   if(visited.has(next)||fin?.name!=='FIN'||fin.values.loop!==link||!e||!edge||edge.index!==fin.values.edge||edge.values.owner!==owner)
      return bad('raw FIN EDGE or BODY binding');
   visited.add(next);
   if(peer?.name!=='FIN'||peer.values.other!==next||peer.values.edge!==edge.index||
      right?.values.backward!==next||left?.values.forward!==next||plus?.name!=='FIN'||plus.values.sense!=='+'||
      sense(fin.values.sense)!==-sense(peer.values.sense)||co.sense!==(fin.values.sense==='+')||
      (co.sense?plus.index!==next:plus.index!==peer.index))
      return bad('raw FIN reciprocity or direction');
   if(peerFace?.name!=='FACE'||peerFace.index===a.index||
      ![peerFace.values.shell,peerFace.values.front_shell].some(k=>N.get(k)?.values.body===owner))
      return bad('opposed FIN face ownership');
   if(seenEdge.has(edge.index))return bad('repeated EDGE');
   seenEdge.add(edge.index);
   const c=N.get(edge.values.curve),q=c?.values;
   if(e.tolerant||!['LINE','CIRCLE'].includes(c?.name)||c.name.toLowerCase()!==e.curve.type||q.node_id!==e.curve.node)
      return bad('not direct LINE or CIRCLE');
   if((sense(q.sense)===1)!==e.sameSense)return bad('raw curve sense');
   const vv=[peer.values.vertex||0,fin.values.vertex||0];
   const ring=c.name==='CIRCLE'&&loop.coedges.length===1&&vv[0]===vv[1];
   if(!ring&&(!vv[0]||!vv[1]||vv[0]===vv[1]))return bad('missing or equal partial endpoints');
   if(j===1)first=vv[0];
   else if(vv[0]!==last)return bad('ordered raw vertex chain');
   last=vv[1];
   let pts=[];
   if(vv[0]){
    const ids=co.sense?e.v:e.v?.slice().reverse();
    if(ids?.length!==2)return bad('decoded endpoint pair missing');
    for(let k=0;k<2;k++){
     const v=N.get(vv[k]),t=N.get(v?.values.point);
     if(v?.name!=='VERTEX'||t?.name!=='POINT'||V.get(ids[k])?.index!==v.index||
         !eq(M.vertices.get(ids[k]).p,t.values.pvec))return bad('raw POINT or endpoint ordering');
     pts.push(vec(t.values.pvec));
    }
    if(vs.has(vv[0]))return bad('repeated vertex in loop');vs.add(vv[0]);
    const key=pts[0].join(',');
    if(coordinates.has(key))flaws.add('repeated coordinate in loop');coordinates.add(key);
    if(pts.some(w=>dot(sub(w,O),A)!==0n))flaws.add('endpoint off plane');
   }else if(e.v!==null)return bad('vertexless ring has decoded endpoints');
   if(c.name==='LINE'){
    types.line++;
    const z=vec(q.pvec),d=vec(q.direction);
    if(zero(d)||dot(A,sub(z,O))!==0n||dot(A,d)!==0n)flaws.add('line support off plane');
    if(pts.some(w=>!zero(cross(sub(w,z),d))))flaws.add('endpoint off line');
    if(sign(dot(d,sub(pts[1],pts[0])))!==sense(q.sense)*sense(fin.values.sense))flaws.add('line direction');
   }else{
    types[ring?'ring':'arc']++;
    const n=vec(q.normal),u=vec(q.x_axis),z=vec(q.centre),r=exact(q.radius);
    const frame=!zero(n)&&!zero(u)&&dot(n,u)===0n&&r>0n;
    if(!frame)flaws.add('circle frame');
    if(!zero(cross(n,A))||dot(A,sub(z,O))!==0n)flaws.add('circle support off plane');
    const offsets=pts.map(w=>sub(w,z));
    const on=offsets.every(w=>dot(n,w)===0n&&dot(w,w)===r*r);
    if(!on)flaws.add('endpoint off circle');
    if(frame&&on&&!ring){
      const [u0,u1]=offsets;
      const side=sign(dot(n,cross(u0,u1))),alignment=sign(dot(u0,u1)),s=sense(q.sense)*sense(fin.values.sense);
      if(side===0&&alignment!==-1)flaws.add('coincident arc positions');
      else directions.push({edge:e.id,first:j-1,senseOnCircle:s,senseOnFace:s*sign(dot(n,A))*direction,
        ifSimpleSweep:side===0?'half':side===s?'minor':'major',
        ifReversedSimpleSweep:side===0?'half':side===s?'major':'minor'});
    }
   }
   chain.push([fin.index,peer.index,edge.index,c.index,...vv]);
   next=fin.values.forward;
  }while(next!==L.values.fin);
  if(j!==loop.coedges.length||last!==first)return bad('open or incomplete raw loop');
  loops.push({types,directions,chainDigest:hash(Buffer.from(JSON.stringify(chain)))});
  link=L.values.next;
 }
 if(i!==f.loops.length)return bad('unmatched raw loops');
 return {face:f.id,surface:p.values.node_id,status:flaws.size?'exact geometry refusal':'exact finite supports',flaws:[...flaws].sort(),loops};
}

const out=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 if(!targets.get(h)?.size)continue;
 const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(n=>[n.index,n])),[F,E,V]=maps(p,N),rows=[];
 for(const f of M.faces)if(targets.get(h).has(f.id))rows.push(check(f,M,N,F,E,V));
 assert.equal(rows.length,targets.get(h).size);
 if(rows.length)out.push({h,group,code:q.code,config:q.sel.selected,rows});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));

