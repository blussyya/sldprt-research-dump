 const node=(n,k,type)=>{
  const rt=N.get(pointer(n,k)?.value);
  return !type||rt?.name===type?rt:null;
 };
 const extent=(n,k)=>{
  if(!n)return null;
  rawNode(n);
  const s=span(n,k);
  if(!s||s.start<n.start||s.end>n.end)return null;
  return s;
 };
 const raw=(s)=>xt.subarray(s.start,s.end);
 const data=(n,k,width)=>{
  const s=extent(n,k);
  return s&&s.end-s.start===width?[s,raw(s)]:null;
 };
 const limit=(n,k)=>{
  const L=node(n,k,'LIMIT'),tt=extent(L,'type'),vec=extent(L,'hvec');
  if(!L||!tt||tt.end-tt.start!==1)return null;
  const type=String.fromCharCode(xt[tt.start]);assert.equal(type,L.values.type);
  return {L,type,vec,blob:type==='L'&&vec?.end-vec?.start===24?raw(vec):null};
 };
 function geometryOwner(I){
  const owner=node(I,'owner');
  if(!owner)return {kind:'unresolved owner',fins:[]};
  const next=owner.name==='TRIMMED_CURVE'&&node(owner,'basis_curve')===I;
  const E=next?node(owner,'owner','EDGE'):owner.name==='EDGE'?owner:null;
  if(E?.name!=='EDGE'||node(E,'curve')!==(next?owner:I))return {kind:owner.name,fins:[]};
  const fin=node(E,'fin','FIN'),peer=node(fin,'other','FIN');
  if(!fin||!peer||fin===peer||node(peer,'other')!==fin||
       node(fin,'edge')!==E||node(peer,'edge')!==E)return {kind:'unverified EDGE FIN pair',fins:[]};
  const B=node(E,'owner','BODY');
  if(!B)return {kind:'unverified EDGE owner',fins:[]};
  const fns=[fin,peer].map(f=>{
   const v=node(f,'vertex','VERTEX'),q=node(v,'point','POINT'),buf=data(q,'pvec',24);
   if(!v||node(v,'owner')!==B||!q||node(q,'owner')!==v||!buf)return null;
   return [f.index,v.index,q.index,buf[0].start,buf[1]];
  });
  return {kind:next?'EDGE through declared trim':'direct EDGE',edge:E.index,fins:fns};
 }
 const candidates=[];
 for(const I of g.nodes.filter(n=>n.name==='INTERSECTION')){
  emit('INTERSECTION nodes');
  const C=node(I,'chart','CHART');
  if(!C){emit('no typed CHART');continue;}
  if(!owned(C,I,'chart')){emit('CHART shared pointer');continue;}
  const n=scalar(C,'chart_count','d');
  if(!Number.isInteger(n)||n<1||C.length!==n){emit('CHART count withheld');continue;}
  const D=data(C,'hvec',24*n);
  if(!D){emit('CHART XYZ extent withheld');continue;}
  const L=['start','end'].map(k=>limit(I,k));
  const cls=node(I,'intersection_data','INTERSECTION_DATA');
  const c=scalar(cls,'uv_type','u');
  const G=geometryOwner(I);
  candidates.push({I,C,n,D,L,c,G});
 }
 const byPoint=new Map();
 for(const {I,L} of candidates) for(const q of L){
   if(!q?.blob)continue;
   const k=q.blob.toString('hex');
   const a=byPoint.get(k)??new Set();a.add(I.index);byPoint.set(k,a);
 }
 const found=[];
 for(const {I,C,n,D,L,c,G} of candidates){
   emit('typed chart extents');
   const sources=I.values.surface.map(x=>N.get(x)?.name??'unresolved');
   for(const j of [0,1]){
     const o=j?(n-1)*24:0, x=D[1].subarray(o,o+24), z=L[j],other=L[1-j];
     const own=!!z?.blob?.equals(x),reverse=!!other?.blob?.equals(x);
     const wrong=Array.from(byPoint.get(x.toString('hex'))??[]).some(id=>id!==I.index);
     const p=G.fins.flatMap(x=>x?[x]:[]);
     const finEqual=p.map(y=>y[4].equals(x));
     const limitRows=z?.blob?Array.from({length:n},(_,k)=>k).filter(k=>D[1].subarray(24*k,24*k+24).equals(z.blob)):[];
     assert(own===limitRows.includes(j?n-1:0));
     const form=z?.type??'unresolved';
     const k1=[j,form,own,reverse,z?.L.index===other?.L.index,wrong].join('|');
     emit('terminal '+k1);
     found.push([I.index,j,C.index,n,D[0].start+o,z?.L.index??null,form,z?.vec?.start??null,
                 z?.vec?z.vec.end-z.vec.start:null,c,sources,own,reverse,wrong,G.kind,G.edge??null,
                 p.map(y=>y.slice(0,4)),finEqual,limitRows]);
   }
 }
 return {counts,found};
}
