const chartRoster=process.env.E1689?new Map(JSON.parse(fs.readFileSync(process.env.E1689)).frames.map(f=>[[f.h,f.stream,f.frame].join(':'),f])):null;
const captured=new WeakMap(),baseParse=X.parse;
X.parse=function(bytes,...args){const g=baseParse(bytes,...args);captured.set(g,sha(bytes));return g;};
const memberRoster=new Map(JSON.parse(fs.readFileSync(process.env.E1448)).rows.map(f=>[f.h,f]));
const B=libraryForChart();
function libraryForChart(){
 return require(S+'/EXP1284/native_selection.cjs').library(R,S);
}
function selection(raw,h){
 const q=memberRoster.get(h);
 if(q?.sel.selected==null||!q.native?.faces)return null;
 const origin=B.archive(raw), pattern=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
 const observed={};
 const safe={...origin,names:origin.names.filter(n=>pattern.test(n)),
             read(n){assert(pattern.test(n));const r=origin.read(n);if(/LocalBodies$/i.test(n))observed.local=sha(r);return r;}};
 const src=B.sourceRows(safe,{ids:[q.sel.selected]},false).get(q.sel.selected);
 const m=B.graphSections(src,'native');
 assert(m&&m.M.faces.length===q.native.faces);
 const sections=new Map(),duplicates=new Set();
 for(const x of src.local){
   if(!x.parsed)continue;
   const hash=captured.get(x.parsed); assert(hash);
   if(sections.has(hash))duplicates.add(hash);
   sections.set(hash,x.rows);
 }
 for(const x of duplicates)sections.delete(x);
 return {config:q.sel.selected,digest:observed.local??null,section:sections};
}

function scaled(w){
 const e=(w>>52n)&2047n;
 assert(e!==2047n&&w!==0xc2bc928f996e0000n);
 const f=(w&((1n<<52n)-1n))+(e===0n?0n:1n<<52n);
 return (w>>63n?-f:f)<<(e===0n?0n:e-1n);
}
const L0=1n<<1074n;
const dot=(p,q)=>p.reduce((a,v,i)=>a+v*q[i],0n);
const diff=(p,q)=>p.map((x,i)=>x-q[i]);
const cross=(a,b)=>[0,1,2].map(i=>a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3]);

function inspect(xt,g,scope,frame,current){
 if(!g.nodes.some(n=>n.name==='CHART'))return null;
 const by=new Map(g.nodes.map(n=>[n.index,n])), spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const idx=g.spans.filter(s=>s.label==='node_index'), ii=new Map(g.nodes.map((n,i)=>[n.index,idx[i]]));
 const incoming=new Map(),out=[],counts={},checked=new Set();
 const key=frame&&[frame.h,frame.stream,frame.frame].join(':');
 const prior=key?chartRoster?.get(key):null;
 if(prior)assert(prior.expandedDigest===frame.expandedDigest&&prior.streamDigest===frame.streamDigest);
 const earlier=new Map(prior?.records.map(c=>[c.chart,c])??[]);
 const bodyRows=new Map(B.bodies(g).map(q=>[q.ptr,q.member]));
 const currentBody=frame&&current?.config===frame.config&&current.digest===frame.streamDigest?
    current.section.get(frame.expandedDigest):null;
 for(const n of g.nodes)for(const p of n.pointers){
    if(!incoming.has(p.target))incoming.set(p.target,[]);
    incoming.get(p.target).push([n.name,n.index,p.field]);
 }
 assert(idx.length===g.nodes.length&&!g.header.littleEndian);
 const chartDecl=g.edits.find(e=>e.name==='CHART');
 const span=(n,k)=>n&&spans.get(n.index+':'+n.name+'.'+k);
 function ptr(a){
   const n=xt.readInt16BE(a);
   if(n>0)return [n-1,2];
   const m=xt.readInt16BE(a+2);assert(n<0&&m>0);return [32767*m-n-1,4];
 }
 function node(n){
   if(checked.has(n.index))return;
   const a=ii.get(n.index),[x,w]=ptr(a.start);
   assert(x===n.index&&a.start+w===a.end&&xt.readInt16BE(n.start)===n.type);
   if(n.length!==null)assert(xt.readInt32BE(a.start-4)===n.length);
   checked.add(n.index);
 }
 function dp(n,k){
   const a=span(n,k);
   if(!a)return [];
   node(n);
   assert(a.kind==='p');
   const vv=Array.isArray(a.value)?a.value:[a.value];
   let q=a.start;
   for(const x of vv){const [j,w]=ptr(q);assert(x===j);q+=w;}
   assert(q===a.end&&JSON.stringify(a.value)===JSON.stringify(n.values[k]));
   return vv;
 }
 const link=(n,k)=>by.get(dp(n,k)[0]);
 function goodRaw(n,k,w,card){
   const a=span(n,k);
   if(!a||a.kind!==w||a.end-a.start!==8*card)return null;
   node(n);
   const vals=a.value.flat();
   assert(vals.length===card);
   for(const [i,x] of vals.entries()){
     const f=xt.readDoubleBE(a.start+8*i);
     assert(Object.is(f,x)||f===-3.14158e13&&x===null);
   }
   return a;
 }
 function words(a,width){
   const p=xt.subarray(a.start,a.end),x=[];
   for(let i=0;i<p.length;i+=width)x.push(p.subarray(i,i+width));
   return x;
 }
 const finite=b=>b.length%8===0&&Array.from({length:b.length/8},(_,i)=>b.readDoubleBE(i*8)).every(x=>Number.isFinite(x)&&x!==-3.14158e13);
 const big=b=>Array.from({length:b.length/8},(_,i)=>scaled(b.readBigUInt64BE(8*i)));
 function oneIncoming(i,n,fld){
   const q=incoming.get(i);
   return q?.length===1&&q[0][0]==='INTERSECTION'&&q[0][1]===n.index&&q[0][2]===fld;
 }
 function bodyOf(f){
   if(f?.name!=='FACE')return null;
   const owners=['shell','front_shell'].flatMap(k=>{
      const s=link(f,k);
      if(!s)return [];
      assert(s.name==='SHELL');
      const a=link(s,'body'),r=link(s,'region'),b=link(r,'body');
      return [a,b].filter(x=>x?.name==='BODY').map(x=>x.index);
   });
   return new Set(owners).size===1?owners[0]:null;
 }
 function edgeProof(c,ss,xyz){
   const e=link(c,'owner'),b=link(e,'owner'),f=link(e,'fin'),p=link(f,'other');
   if(e?.name!=='EDGE'||link(e,'curve')!==c||b?.name!=='BODY')return {status:'archiveNoPrimaryEdge',finHits:[]};
   if(f?.name!=='FIN'||p?.name!=='FIN'||f===p||link(p,'other')!==f||link(p,'edge')!==e||link(f,'edge')!==e||
      f.values.sense!=='+'||p.values.sense!=='-'||dp(f,'curve')[0]!==0||dp(p,'curve')[0]!==0)
      return {status:'archivePrimaryEdgeFINGuardRefused',edge:e.index,finHits:[]};
   const owners=[p,f].map(k=>link(link(k,'loop'),'face'));
   const peer=owners[0]!==owners[1]&&owners.every(x=>bodyOf(x)===b.index)&&owners.map(n=>link(n,'surface')?.index).sort((a,b)=>a-b).join()===ss.map(s=>s.index).sort((a,b)=>a-b).join();
   const vols=[p,f].map(k=>{
     const v=link(k,'vertex'),P=link(v,'point');
     if(v?.name!=='VERTEX'||link(v,'owner')!==b||P?.name!=='POINT'||link(P,'owner')!==v)return null;
     const a=goodRaw(P,'pvec','v',3);
     return a?{v:v.index,position:xt.subarray(a.start,a.end)}:null;
   });
   const finHits=[];
   if(vols.every(Boolean)&&vols[0].v!==vols[1].v&&!vols[0].position.equals(vols[1].position))
     for(const [slot,P] of vols.entries()){
       const matches=xyz.flatMap((b,i)=>b.equals(P.position)?[i]:[]);
       if(matches.length===1&&matches[0]===(slot===0?0:xyz.length-1))finHits.push([slot,matches[0]]);
     }
   const explicit=bodyRows.get(b.index)===1;
   const joined=currentBody?.some(r=>r.ptr===b.index&&r.member===1)??false;
   const status=peer&&explicit&&(joined||!frame)?'selectedPrimaryWithExactFrameBodyJoin':peer?
        'archivePrimaryTwoSupportEdge':'archivePrimaryUnconfirmedSupportPair';
   return {status,edge:e.index,body:b.index,explicit,finHits,faces:owners.map(o=>o?.index??null)};
 }
 for(const c of g.nodes.filter(n=>n.name==='CHART')){
   bump(counts,'typed CHART nodes');
   const inc=incoming.get(c.index);
   const owner=inc?.length===1&&inc[0][0]==='INTERSECTION'&&inc[0][2]==='chart'?by.get(inc[0][1]):null;
   const d=link(owner,'intersection_data'),ss=dp(owner,'surface').map(i=>by.get(i));
   if(!owner||d?.name!=='INTERSECTION_DATA'||link(owner,'chart')!==c||!oneIncoming(d.index,owner,'intersection_data')||
        ss.length!==2||ss.some(x=>!x)){bump(counts,'direct binding refused');continue;}
   const n=c.length, count=span(c,'chart_count'),decl=chartDecl?.fields.find(d=>d.name==='hvec');
   const C=goodRaw(c,'hvec','h',3*n),data=goodRaw(d,'values','f',d.length);
   const limits=[link(owner,'start'),link(owner,'end')];
   const t=span(d,'uv_type'),m=d.values.uv_type;
   if(!C||!data||decl?.kind!=='h'||decl.count!=='*'||n<=0||count?.kind!=='d'||count.end-count.start!==4||
      xt.readInt32BE(count.start)!==n||c.values.chart_count!==n||C.end!==c.end||data.end!==d.end||
      t?.kind!=='u'||t.end-t.start!==1||xt[t.start]!==m||![3,4].includes(m)){
      bump(counts,'compact counted layout refused');continue;
   }
   const width=m===3?2:4,extra=d.length-width*n;
   if((extra!==0&&!(m===4&&extra===4&&limits[1]?.name==='LIMIT'&&limits[1].values.type==='T'))||
      (m===3&&!(ss[0].name==='BLEND_BOUND'&&['CONE','CYLINDER'].includes(ss[1].name)))){
      bump(counts,'companion boundary refused');continue;
   }
   const x=words(C,24),u=words(data,8);
   const old=earlier.get(c.index);earlier.delete(c.index);
   if(frame){
      assert(old&&old.curve===owner.index&&old.data===d.index&&old.sampleCount===n&&old.uvType===m&&old.extraTupleCount===extra/width);
      assert(old.positionRange[0]===C.start&&old.positionRange[1]===C.end&&old.dataRange[0]===data.start&&old.dataRange[1]===data.end);
   }
   const limitRows=[];
   for(const [slot,l] of limits.entries()){
      if(l?.name!=='LIMIT')continue;
      const q=goodRaw(l,'hvec','h',3*l.length);
      if(!q)continue;
      const tp=span(l,'type');
      assert(tp?.kind==='c'&&tp.end-tp.start===1&&String.fromCharCode(xt[tp.start])===l.values.type);
      for(const [j,p] of words(q,24).entries()){
         const hit=x.flatMap((q,i)=>p.equals(q)?[i]:[]);
         limitRows.push([slot,l.index,l.values.type,j,hit]);
      }
   }
   if(old)assert.deepEqual(limitRows,old.limitWitnesses);
   const ordered=limitRows.filter(r=>r[4].length===1&&r[4][0]===(r[0]===0?0:n-1));
   const plane=[];
   if(m===4)for(const [slot,p] of ss.entries()){
      if(p.name!=='PLANE')continue;
      const fr=['pvec','normal','x_axis'].map(k=>goodRaw(p,k,'v',3)).map(s=>s&&xt.subarray(s.start,s.end));
      if(!fr.every(s=>s&&finite(s)))continue;
      const [O,A,X]=fr.map(big),Y0=cross(A,X);
      if(dot(A,A)!==L0*L0||dot(X,X)!==L0*L0||dot(A,X)!==0n)continue;
      assert(Y0.every(a=>a%L0===0n));
      const Y=Y0.map(a=>a/L0);
      for(const [i,q] of x.entries()){
         const pair=u.slice(4*i+2*slot,4*i+2*slot+2);
         if(!finite(q)||!pair.every(finite))continue;
         const dv=diff(big(q),O),uv=pair.map(b=>big(b)[0]);
         if(dv.every((x,j)=>x*L0===uv[0]*X[j]+uv[1]*Y[j]))plane.push([i,slot]);
      }
   }
   if(old)assert.deepEqual(plane.slice().sort((a,b)=>a[0]-b[0]||a[1]-b[1]),
     Object.entries(old.exactPlaneReconstructionRows).flatMap(([i,x])=>x.map(slot=>[Number(i),slot])).sort((a,b)=>a[0]-b[0]||a[1]-b[1]));
   const ep=edgeProof(owner,ss,x);
   const qualifying=ordered.length>0||plane.length>0||ep.finHits.length>0;
   const rowSlots=x.flatMap((b,j)=>finite(b)?[j]:[]);
   const axisDistinguishable=new Set([...ordered.map(z=>z[4][0]),...plane.map(z=>z[0]),...ep.finHits.map(z=>z[1])]);
   const nonSymmetricExample=[...axisDistinguishable].some(j=>new Set(words({start:C.start+24*j,end:C.start+24*(j+1)},8).map(b=>b.toString('hex'))).size===3);
   out.push({chart:c.index,curve:owner.index,companion:d.index,n,support:ss.map(s=>[s.index,s.name]),uvType:m,extra:extra/width,
             limits:limitRows,ordered,plane,edge:ep,status:qualifying?'checked serialized coordinates':'no independent coordinate witness',
             finiteRows:rowSlots,hasAxisDistinguishingWitness:nonSymmetricExample,bounds:[C.start,C.end]});
 }
 assert(!earlier.size);
 if(frame&&prior)assert(out.length===prior.records.length);
 return out.length||counts['typed CHART nodes']?{records:out,counts}:null;
}
