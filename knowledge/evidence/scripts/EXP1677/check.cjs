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
const BITS=Buffer.alloc(8),MASK=(1n<<52n)-1n,unit=1n<<1074n;
function exact(x){
 BITS.writeDoubleLE(x);const b=BITS.readBigUInt64LE(),e=Number(b>>52n&2047n),m=b&MASK;
 const v=e?(m|(1n<<52n))<<BigInt(e-1):m;
 return b>>63n?-v:v;
}
const vec=x=>x?.length===3&&x.every(Number.isFinite)?Array.from(x,exact):null;
const sub=(a,b)=>a.map((v,i)=>v-b[i]),dot=(a,b)=>a.reduce((z,v,i)=>z+v*b[i],0n);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const zero=a=>a.every(x=>x===0n);
function ratioBin(n,d){
 if(!n)return null;
 assert(n>0n&&d>0n);
 let k=Math.floor((n.toString(2).length-d.toString(2).length)/2);
 const atLeast=j=>j>=0?n>=d<<BigInt(j*2):(n<<BigInt(-j*2))>=d;
 while(!atLeast(k))k--;
 while(atLeast(k+1))k++;
 assert(atLeast(k)&&!atLeast(k+1));
 return [k,k+1];
}
const scope=JSON.parse(fs.readFileSync(process.argv[7]));
assert.equal(scope.length,32);
const targets=new Map();
for(const t of scope)targets.set(t.h,[...(targets.get(t.h)??[]),t]);
const mixedRows=[],counts={};
const bump=(q,k,n=1)=>{q[k]=(q[k]??0)+n;};
const same=(a,b)=>a.length===b.length&&a.every(x=>b.includes(x));
function checkBody(N,M,P,F,t){
 const id=t.body,B=N.get(id);
 const own=P.nodes.filter(n=>n.name==='FACE'&&[n.values.shell,n.values.front_shell].some(k=>N.get(k)?.values.body===id));
 const chosen=M.faces.filter(f=>f.body===id),byRaw=new Map(chosen.map(f=>[F.get(f.id)?.index,f]));
 assert(B?.name==='BODY'&&B.values.body_type===3&&!(P.hidden??[]).includes(id));
 const member=L.bodies({nodes:P.nodes}).find(x=>x.ptr===id)?.member;
 assert(member===1&&member===t.typedMember);
 assert(byRaw.size===own.length&&own.length===t.nativeFaceCount&&same(own.map(n=>n.index),t.faces.map(f=>f.face)));
 const edgeSet=new Set(P.nodes.filter(n=>n.name==='EDGE'&&n.values.owner===id).map(n=>n.index));
 assert.equal(edgeSet.size,t.edgeCount);
 const directSet=new Set([...edgeSet].filter(x=>N.get(N.get(x).values.curve)?.name==='LINE'));
 const tested=new Set(),proved=new Map(),faces=[],failures={};
 for(const item of t.faces){
  const face=byRaw.get(item.face),n=N.get(item.face),surface=N.get(n.values.surface);
  assert(face&&n.values.node_id===item.faceId&&surface?.name===item.kind&&surface?.index===item.support);
  const bad=[],edges=[],skipped={},excludedNonLine={},bound=new Set();
  let next=n.values.loop;
  for(const [lid,closed,old] of item.loops){
   assert.equal(next,lid);
   const l=N.get(lid),fin0=l?.values.fin;
   assert(l?.name==='LOOP'&&l.values.face===n.index);
   next=l.values.next;
   const coedges=[],seen=new Set();
   let cur=fin0;
   while(cur&&!seen.has(cur)){
    const u=N.get(cur);
    if(u?.name!=='FIN'||u.values.loop!==lid)break;
    seen.add(cur);
    coedges.push(u);
    cur=u.values.forward;
   }
   assert.equal(cur===fin0&&coedges.length>0,closed);
   assert.equal(coedges.length,old.length);
   for(const [j,u] of coedges.entries()){
    const e=N.get(u.values.edge),c=N.get(e?.values.curve),v=N.get(u.values.other);
    assert.deepEqual([e?.index??null,c?.name??null,N.get(c?.values.basis_curve)?.name??null,
       N.get(u.values.curve)?.name??null,N.get(v?.values.curve)?.name??null,u.values.vertex??null,v?.values.vertex??null],old[j]);
    if(c?.name!=='LINE'){
      const kind=c?.name??'noPrimaryCurve';
      bump(excludedNonLine,kind);continue;
    }
    const reason=()=>{
      if(!closed)return 'unclosedRawFaceLoop';
      if(N.get(u.values.forward)?.values.backward!==u.index||N.get(u.values.backward)?.values.forward!==u.index)
        return 'unprovedLocalLoopLinks';
      if(!e||e.name!=='EDGE'||!edgeSet.has(e.index))return 'notSameBodyEdge';
      const a=N.get(e.values.fin),b=N.get(a?.values.other);
      if(a?.name!=='FIN'||b?.name!=='FIN'||b.values.other!==a.index||a.values.edge!==e.index||b.values.edge!==e.index||
         a.values.sense!=='+'||b.values.sense!=='-'||![a.index,b.index].includes(u.index))return 'unprovedReciprocalFins';
      if(![a,b].every(f=>{
        const p=N.get(f.values.vertex),q=N.get(p?.values.point);
        return p?.name==='VERTEX'&&p.values.owner===id&&q?.name==='POINT'&&q.values.owner===p.index&&!!vec(q.values.pvec);
      }))return 'unprovedOwnedPoints';
      const O=vec(c.values.pvec),D=vec(c.values.direction);
      if(!O||!D||zero(D))return 'unprovedLiteralLine';
      return null;
    };
    const refusal=reason();
    if(refusal){bump(skipped,refusal);bump(failures,refusal);continue;}
    if(bound.has(e.index))continue;
    bound.add(e.index);tested.add(e.index);
    if(!proved.has(e.index)){
      const a=N.get(e.values.fin),b=N.get(a.values.other),O=vec(c.values.pvec),D=vec(c.values.direction),d2=dot(D,D);
      const ep=[b,a].map(f=>{
        const v=N.get(f.values.vertex),p=N.get(v.values.point),w=sub(vec(p.values.pvec),O),cp=cross(w,D),sq=dot(cp,cp);
        assert.equal(sq===0n,w.every((x,i)=>x*d2===dot(w,D)*D[i]));
        const rb=ratioBin(sq,d2*unit*unit);
        const flip=cross(w,D.map(x=>-x));
        assert.equal(dot(flip,flip),sq);
        return {v:v.index,p:p.index,bin:rb};
      });
      proved.set(e.index,{edge:e.index,line:c.index,lineOwner:c.values.owner,positiveFin:a.index,negativeFin:b.index,
        secondaryFinCurveTypes:[a,b].map(f=>N.get(f.values.curve)?.name??null),endpoints:ep});
    }
    const r=proved.get(e.index);
    edges.push({edge:e.index,rawLoop:lid,faceFin:u.index});
    for(const p of r.endpoints)if(p.bin)bad.push([e.index,p.v]);
   }
  }
  assert(!next);
  faces.push({face:n.index,kind:surface.name,edges,offLine:bad,skipped,excludedNonLine});
 }
 const flat=[...proved.values()].sort((a,b)=>a.edge-b.edge);
 assert(flat.length===tested.size);
 const misses=flat.flatMap(e=>e.endpoints.map(p=>p.bin).filter(Boolean));
 return {h:t.h,code:t.code,config:t.config,body:id,faces,
         rawDirectLineEdges:directSet.size,rawOwnedEdges:edgeSet.size,
         notCheckedDirectLineEdges:[...directSet].filter(z=>!tested.has(z)).sort((a,b)=>a-b),
         proofEdges:flat,failures,strictRefusal:misses.length>0};
}
for(const f of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ORI,f)),h=hash(raw),ts=targets.get(h);
 if(!ts)continue;
 targets.delete(h);
 const q=proof.get(h);
 assert(q?.sel?.selected===0);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F]=maps(P,N);
 for(const t of ts){
  assert(t.code===q.code&&t.config===q.sel.selected);
  const r=checkBody(N,M,P,F,t);mixedRows.push(r);
  bump(counts,'bodies');bump(counts,r.strictRefusal?'strictlyRefused':'unresolvedBodies');
  bump(counts,'faces',r.faces.length);
  bump(counts,'directLineEdges',r.rawDirectLineEdges);
  bump(counts,'uncheckedDirectLineEdges',r.notCheckedDirectLineEdges.length);
  for(const f of r.faces){
    bump(counts,'checkedFaceEdgeUses',f.edges.length);
    bump(counts,'nonzeroFaceEdgeEndpointUses',f.offLine.length);
    for(const [k,n] of Object.entries(f.excludedNonLine))bump(counts,'excludedCarrier:'+k,n);
  }
  for(const e of r.proofEdges){
    bump(counts,e.lineOwner===e.edge?'primaryLineOwnedByTestedEdge':'primaryLineOtherOwner');
    if(e.secondaryFinCurveTypes.some(Boolean))bump(counts,'edgeUsesWithSecondaryFinCurve');
    for(const p of e.endpoints){
    bump(counts,'checkedEdgeEndpointUses');
    bump(counts,p.bin?'positiveEndpointMisses':'exactEndpointUses');
    }
  }
 }
}
assert(!targets.size&&mixedRows.length===32);
console.log(JSON.stringify({counts,mixedRows:mixedRows.sort((a,b)=>a.h.localeCompare(b.h)||a.body-b.body)}));
