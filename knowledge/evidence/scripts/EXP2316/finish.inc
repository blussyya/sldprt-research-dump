 const FINS=g.nodes.filter(n=>n.name==='FIN');
 const finByEdge=new Map(),finByVertex=new Map(),detail=[];
 function add(m,k,v){const a=m.get(k)??[];a.push(v);m.set(k,a);}
 for(const f of FINS){
     add(finByEdge,f.values.edge,f);
     add(finByVertex,f.values.vertex,f);
 }
 function slot(n,k){
    if(!n)return {state:'unbound'};
    const r=span(n,k);
    if(!r){assert(!Object.hasOwn(n.values,k));return {state:'omitted'};}
    assert(r.kind==='p'&&r.start>=n.start&&r.end<=n.end);
    const p=pointer(n,k);
    assert(p===r);
    const raw=xt.subarray(r.start,r.end).toString('hex'), to=N.get(p.value);
    return {state:p.value===0?'literalNull':to?'typedPositive':'unresolvedPositive',to,word:raw,
         offset:r.start,end:r.end,decoded:p.value};
 }
 const get=(n,k)=>slot(n,k).to;
 function fields(n,k){const {to,...r}=slot(n,k);if(to)r.targetType=to.name;return r;}
 function rawSense(n){
    const a=span(n,'sense');
    if(!a||a.kind!=='c'||a.start<n.start||a.end!==a.start+1||a.end>n.end)return null;
    const v=String.fromCharCode(xt[a.start]);
    assert(v===n.values.sense);
    return v;
 }
 function loopAttached(f,B){
    const l=get(f,'loop'),face=get(l,'face'),sh=get(face,'shell'),r=get(sh,'region');
    const roots=[get(sh,'body'),get(r,'body')].filter(Boolean);
    if(l?.name!=='LOOP'||face?.name!=='FACE'||sh?.name!=='SHELL'||r?.name!=='REGION'||
       !roots.length||roots.some(q=>q!==B))return null;
    const L=new Set();let q=get(face,'loop');
    while(q&&!L.has(q.index)){
       if(q.name!=='LOOP'||get(q,'face')!==face)return null;
       L.add(q.index);q=get(q,'next');
    }
    if(q||!L.has(l.index))return null;
    const root=get(l,'fin'),M=new Set();q=root;
    while(q&&!M.has(q.index)){
       if(q.name!=='FIN'||get(q,'loop')!==l||get(get(q,'forward'),'backward')!==q)return null;
       M.add(q.index);q=get(q,'forward');
    }
    return q===root&&M.has(f.index)?{loop:l.index,face:face.index}:null;
 }
 function chain(V,B,f){
    if(V?.name!=='VERTEX'||get(V,'owner')!==B)return null;
    const head=slot(V,'fin');let j=head.to;const M=new Set(),order=[];
    if(j?.name!=='FIN')return {head:fields(V,'fin'),status:'head absent or not FIN'};
    let stop;
    while(j&&!M.has(j.index)){
       if(j.name!=='FIN'||get(j,'vertex')!==V||get(get(j,'edge'),'owner')!==B)
           return {head:fields(V,'fin'),status:'different owner or vertex in chain'};
       M.add(j.index);order.push(j.index);stop=slot(j,'next_at_vx');j=stop.to;
    }
    const owns=(finByVertex.get(V.index)??[]);
    const valid=!j&&stop?.state==='literalNull'&&M.has(f.index)&&owns.length===M.size&&owns.every(q=>M.has(q.index));
    return {head:fields(V,'fin'),status:valid?'complete typed chain':'incomplete typed chain',
        count:M.size,claimedByFrame:owns.length,finPosition:order.indexOf(f.index),chainTail:fields(N.get(order.at(-1)),'next_at_vx')};
 }
 for(const f of FINS){
    const l=fields(f,'loop');
    if(!['literalNull','omitted'].includes(l.state))continue;
    emit('unlooped candidates');
    const e=get(f,'edge'),o=get(f,'other'),B=get(e,'owner');
    if(e?.name!=='EDGE'||B?.name!=='BODY'||o?.name!=='FIN'||o===f||get(o,'other')!==f||get(o,'edge')!==e||
       ![f,o].includes(get(e,'fin'))||[rawSense(f),rawSense(o)].sort().join('')!=='+-'||
       finByEdge.get(e.index)?.length!==2){emit('unlooped EDGE reciprocal pair refused');continue;}
    const peer=loopAttached(o,B);
    if(!peer){emit('unlooped peer owned FACE loop refused');continue;}
    emit('owned open-rim candidates');
    const fields0=Object.fromEntries(['loop','forward','backward','curve','vertex','next_at_vx'].map(k=>[k,fields(f,k)]));
    const V=get(f,'vertex'),p=get(f,'next_at_vx'),Q=get(p,'edge'),mate=get(o,'vertex');
    const vs=fields0.vertex.state,ns=fields0.next_at_vx.state;
    const baseNull=['loop','forward','backward','curve'].every(k=>fields0[k].state==='literalNull');
    const otherEdgePositive=p?.name==='FIN'&&Q?.name==='EDGE'&&Q!==e&&get(Q,'owner')===B&&
         V?.name==='VERTEX'&&get(V,'owner')===B&&get(p,'vertex')===V;
    const bothNoV=vs==='literalNull'&&slot(o,'vertex').state==='literalNull';
    const group=!baseNull?'owned rim base links not four stored nulls':
        otherEdgePositive?'four nulls plus same vertex successor on different EDGE':
        ns==='literalNull'&&bothNoV?'five nulls plus vertexless reciprocal pair':
        ns==='literalNull'&&V?.name==='VERTEX'?'five nulls plus actual VERTEX':
        ns==='omitted'?'four nulls plus omitted successor':
        ns==='typedPositive'?'four nulls plus other positive successor':
        'owned rim other successor/vertex combination';
    emit(group);
    emit('next_at_vx '+ns);
    const ch=chain(V,B,f);
    if(ch)emit('vertex chain '+ch.status);
    const out={edge:e.index,fin:f.index,peerFin:o.index,body:B.index,peer,
        group,bodyType:B.values.body_type,nextAttachment:otherEdgePositive?loopAttached(p,B):null,fields:fields0,peerVertex:fields(o,'vertex'),currentVertex:V?.index??null,peerVertexId:mate?.index??null,
        nextEdge:Q?.index??null,nextVertex:get(p,'vertex')?.index??null,chain:ch};
    detail.push(out);
 }
 return {counts,rows:detail};
}
const out=[];
const wanted=new Map(JSON.parse(fs.readFileSync(CHECK)).rows.map(q=>[q.h,q]));
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(k=>k==='.git'||k==='not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=wanted.get(h);
 if(!q)continue;wanted.delete(h);
 const cfg=q.sel?.selected;
 if(cfg===null||cfg===undefined)continue;
 const A=L.archive(raw);
 assert.equal(+A.code,+q.code);
 const names=A.names.filter(n=>{
  const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
  return m&&Number(m[1]??0)===cfg;
 });
 const result={h,group:q.group,code:+q.code,config:cfg};
 out.push(result);
 if(names.length!==1){result.status=names.length?'multipleOrdinaryPrimary':'noOrdinaryPrimary';continue;}
 const stream=A.read(names[0]),s=P.sections(stream,0,codec);
 if(s.error||!s.out?.length||s.out[0].kind!=='partition'){result.status='unsupportedOrdinaryFrame';continue;}
 const bytes=Buffer.from(s.out[0].body),g=X.parse(bytes,true);
 if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian){
    result.status='unsupportedNativeTransmit';continue;
 }
 result.status='complete';
 result.digest=sha(bytes);result.streamDigest=sha(stream);
 Object.assign(result,inspect(bytes,g));
}
assert.equal(wanted.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
