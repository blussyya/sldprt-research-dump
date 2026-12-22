function auditOwnedBody(bytes,g,N,body){
 const sp=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 function span(n,k){const s=sp.get(n.index+':'+n.name+'.'+k);assert(s&&s.start>=n.start&&s.end<=n.end);return s;}
 function ptr(n,k){
  const s=span(n,k);assert(s.kind==='p');
  const a=bytes.readInt16BE(s.start),v=a>0?a-1:bytes.readInt16BE(s.start+2)*32767-a-1;
  assert(a!==0&&s.end-s.start===(a>0?2:4)&&v===n.values[k]);return v;
 }
 const get=(n,k)=>N.get(ptr(n,k));
 function words(n,k){
  const s=span(n,k),v=[n.values[k]].flat();assert(s.end-s.start===v.length*8);
  return v.map((x,i)=>{assert(Number.isFinite(x)&&Object.is(x,bytes.readDoubleBE(s.start+i*8)));return exact(x);});
 }
 const sq=x=>dot(x,x), zero=x=>!x.some(Boolean);
 function senseWord(n){
  const a=span(n,'sense'),ch=String.fromCharCode(bytes[a.start]);
  assert(a.kind==='c'&&a.end===a.start+1&&ch===n.values.sense&&(ch==='+'||ch==='-'));
  return ch==='+'?1:-1;
 }
 function power(n,d){
  let k=n.toString(2).length-d.toString(2).length;
  if(k>=0?n<(d<<BigInt(k)):(n<<BigInt(-k))<d)k--;
  return k;
 }
 function bins(dotValue,normal){
  if(!dotValue)return null;
  const k=Math.floor((power(dotValue*dotValue,sq(normal))-2148)/2);
  return [k,k+1];
 }
 function onPlane(mark,P){
  const d=dot(subtract(P,mark.O),mark.N);
  return {sign:sign(d),distanceMetres:bins(d,mark.N)};
 }
 function vertex(f){
  const v=get(f,'vertex'),p=get(v,'point');assert(v.type===18&&p.type===29&&ptr(v,'owner')===body.ptr&&ptr(p,'owner')===v.index);
  return {v:v.index,p:p.index,xyz:words(p,'pvec')};
 }

 const shellList=N.get(body.ptr);
 assert(shellList.name==='BODY');
 const regions=[], shells=[], rosters=[];
 for(let r=get(shellList,'region');r;r=get(r,'next')){
   assert(r.name==='REGION'&&ptr(r,'body')===body.ptr&&!regions.includes(r.index));regions.push(r.index);
   for(let s=get(r,'shell');s;s=get(s,'next')){
     assert(s.name==='SHELL'&&ptr(s,'region')===r.index&&!shells.includes(s.index));shells.push(s.index);
     for(const [head,link] of [['face','next'],['front_face','next_front']]){
       const ids=[];
       for(let f=get(s,head);f;f=get(f,link)){
         assert(f.name==='FACE'&&!ids.includes(f.index));ids.push(f.index);
       }
       if(ids.length)rosters.push(ids);
     }
   }
 }
 assert(rosters.length===2&&rosters[0].length===164&&rosters[1].length===164&&rosters[0].every(v=>rosters[1].includes(v)));
 const faces=new Map(),edges=new Set(),vertices=new Set(),usesSeen=new Set(),loopsSeen=new Set();
 for(const id of rosters[0]){
   const f=N.get(id),support=get(f,'surface'),loops=[];
   assert(support&&shells.includes(ptr(f,'shell'))&&shells.includes(ptr(f,'front_shell')));
   for(let l=get(f,'loop');l;l=get(l,'next')){
     assert(l.name==='LOOP'&&ptr(l,'face')===id&&!loopsSeen.has(l.index));loopsSeen.add(l.index);
     const uses=[];let a=get(l,'fin');const start=a.index;
     do {
       const z=a,o=get(z,'other'),e=get(z,'edge'),c=get(e,'curve'),v0=get(o,'vertex'),v1=get(z,'vertex'),n=get(z,'forward');
       assert(!usesSeen.has(z.index)&&ptr(z,'loop')===l.index&&ptr(o,'other')===z.index&&ptr(o,'edge')===e.index&&ptr(e,'owner')===body.ptr);
       assert(senseWord(z)===-senseWord(o)&&ptr(n,'backward')===z.index&&ptr(get(n,'other'),'vertex')===ptr(z,'vertex'));
       assert(get(e,'fin').index===z.index||get(e,'fin').index===o.index);
       usesSeen.add(z.index);edges.add(e.index);[v0,v1].filter(Boolean).forEach(v=>vertices.add(v.index));
       const vv=[o,z].map(k=>ptr(k,'vertex')?vertex(k):null);
       const out={fin:z.index,edge:e.index,curve:c?.index??null,type:c?.name??null,vertices:vv.map(v=>v?.v??null),points:vv.map(v=>v?.p??null),peerFace:ptr(get(o,'loop'),'face')};
       assert(rosters[0].includes(out.peerFace));
       if(support.name==='PLANE'){
         const O=words(support,'pvec'),N=words(support,'normal');assert(!zero(N));
         out.plane=vv.map(v=>v?onPlane({O,N},v.xyz):null);
         if(c?.name==='LINE'){
           const A=words(c,'pvec'),D=words(c,'direction');assert(!zero(D));
           out.lineEndpoints=vv.map(v=>v?zero(cross(subtract(v.xyz,A),D)):null);
           out.fullLineOnPlane=dot(N,D)===0n&&dot(N,subtract(A,O))===0n;
         }
       }
       uses.push(out);a=n;
     }while(a.index!==start);
     loops.push({loop:l.index,uses});
   }
   faces.set(id,{id,support:support.index,type:support.name,loops});
 }
 assert(edges.size===482&&vertices.size===316&&usesSeen.size===964);
 for(const [kind,observed] of [['EDGE',edges],['VERTEX',vertices]]){
   const byOwner=g.nodes.filter(n=>n.name===kind&&ptr(n,'owner')===body.ptr);
   assert(byOwner.length===observed.size&&byOwner.every(n=>observed.has(n.index)));
 }
 assert([...faces.values()].flatMap(f=>f.loops.flatMap(l=>l.uses)).every(x=>x.points.length===2));
 const all=[...faces.values()].sort((a,b)=>a.id-b.id),miss=all.flatMap(f=>f.loops.flatMap(l=>l.uses.filter(u=>u.plane?.some(x=>x?.sign)).map(u=>({face:f.id,support:f.support,loop:l.loop,...u}))));
 const neighbors=[2331,3593,1031,3611];
 const witness=miss.find(m=>m.face===1031&&m.edge===4336);
 assert(witness.fullLineOnPlane&&witness.lineEndpoints[0]===false&&witness.lineEndpoints[1]===true);
 return {regions,shells,loops:loopsSeen.size,edges:edges.size,vertices:vertices.size,fins:usesSeen.size,faces:all,
        planePointMissUses:miss.length,planePointMissFaces:new Set(miss.map(v=>v.face)).size,neighborMisses:miss.filter(m=>neighbors.includes(m.face)),firstMiss:miss[0],lineWitness:witness};
}
