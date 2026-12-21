from pathlib import Path
import sys
raw=Path(sys.argv[1]).read_text()
p=raw[raw.index('  const select='):raw.index('  const F=N.get')]
print("""function inspect(b,x,t,proof){
 if(!proof.h.startsWith('c292e7e2')||proof.stream!==0||proof.frame!==0||proof.config!==0)return null;
 const N=new Map(x.nodes.map(n=>[n.index,n])), spans=new Map(x.spans.map(z=>[z.node+':'+z.label,z]));
 const rows=[],incoming=new Map(),ids=[5793,5813,5827,5846,5858,5863,5798];
 for(const n of x.nodes)for(const p of n.pointers){
  if(!incoming.has(p.target))incoming.set(p.target,[]);
  incoming.get(p.target).push([n.index,n.name,p.field]);
 }
"""+p+"""
 function get(n,k){
   if(!n)return null;
   const a=spans.get(n.index+':'+n.name+'.'+k);
   return a?.kind==='p'?ref(n,k):null;
 }
 function vec(n,k){return vals(n,k,spans.get(n.index+':'+n.name+'.'+k)?.kind);}
 function exact(h){
   const a=BigInt('0x'+h), e=Number((a>>52n)&2047n), m=a&((1n<<52n)-1n);
   assert(e!==2047&&a!==0xc2bc928f996e0000n);
   const y=e?((1n<<52n)|m)<<BigInt(e-1):m;
   return a>>63n?-y:y;
 }
 function trip(h){assert(h.length===48);return h.match(/.{16}/g).map(exact);}
 function power(a,d){
   const x=a<0n?-a:a;
   if(!x)return null;
   let k=x.toString(2).length-d.toString(2).length;
   if((k>=0?x<d<<BigInt(k):x<<BigInt(-k)<d))k--;
   return [k,k+1];
 }
 const dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0n);
 const eq=(a,b)=>a.every((v,j)=>v===b[j]);
 const bodyOf=s=>s?.name==='SHELL'?get(s,'body')??get(get(s,'region'),'body'):null;
 for(const i of ids){
   const I=N.get(i),B=refs(I,'surface'),C=ref(I,'chart'),D=ref(I,'intersection_data');
   assert(I.name==='INTERSECTION'&&B[0]?.name==='PLANE'&&B[1]?.name==='B_SURFACE'&&C?.name==='CHART'&&D?.name==='INTERSECTION_DATA');
   const Q=trip(vec(B[0],'pvec')[2]), A=trip(vec(B[0],'normal')[2]), norm=dot(A,A);
   assert(norm>0n);
   const U=1n<<1074n;
   function off(h){
      const T=trip(h), d=dot(T.map((v,j)=>v-Q[j]),A);
      return {zero:!d,powerSquared:power(d*d,norm*U*U)};
   }
   const terms=['start','end'].map(k=>{
      const T=ref(I,k);assert(T.name==='LIMIT'&&T.values.type==='L');
      const v=vec(T,'hvec');assert(v[1]-v[0]===24);
      return [T.index,v];
   });
   const rawChart=vec(C,'hvec');
   const obs=terms.map(([id,v],k)=>{
      const h=v[2],tip=k===0?rawChart[2].slice(0,48):rawChart[2].slice(-48);
      return {id,span:v.slice(0,2),echoesChart:h===tip,plane:off(h)};
   });
   assert(obs.every(v=>v.echoesChart));
   const owner=ref(I,'owner');
   const fs=[],allEdges=(incoming.get(I.index)??[]).filter(z=>z[1]==='EDGE'&&z[2]==='curve').map(z=>N.get(z[0]));
   let body=null;
   if(owner?.name==='EDGE'){
      assert(ref(owner,'curve')===I&&allEdges.length===1&&allEdges[0]===owner);
      body=ref(owner,'owner');assert(body?.name==='BODY');
      const F=ref(owner,'fin'),G=ref(F,'other');
      assert(F?.name==='FIN'&&G?.name==='FIN'&&F!==G&&ref(G,'other')===F&&ref(F,'edge')===owner&&ref(G,'edge')===owner);
      for(const fin of [F,G]){
         const loop=ref(fin,'loop'),face=ref(loop,'face'),S0=ref(face,'surface');
         assert(loop.name==='LOOP'&&face.name==='FACE'&&bodyOf(ref(face,'shell'))===body);
         const s=spans.get(fin.index+':FIN.sense');assert(s?.kind==='c'&&b[s.start]===fin.values.sense.charCodeAt(0));
         const vertex=ref(fin,'vertex'),point=get(vertex,'point');
         if(vertex)assert(vertex.name==='VERTEX'&&point?.name==='POINT'&&ref(point,'owner')===vertex);
         const p=get(fin,'curve'),cs=select(fin,'curve','p');
         assert(cs.value===0&&cs.end-cs.start===2&&b.readUInt16BE(cs.start)===1&&!p);
         let uv=null;
         if(p?.name==='TRIMMED_CURVE'){
            const basis=ref(p,'basis_curve'),host=basis?.name==='SP_CURVE'?get(basis,'surface'):null;
            const pc=basis?.name==='SP_CURVE'?get(basis,'b_curve'):null;
            const parms=['parm_1','parm_2'].map(k=>vec(p,k));
            uv={ownerMatches:ref(p,'owner')===fin,basis:basis?.name??null,host:host?.index??null,
                ownHost:host===S0,pc:pc?.name??null,parameters:parms.map(v=>v.slice(0,2)),
                nonzeroInterval:!eq(parms.map(q=>exact(q[2])),parms.map(q=>exact(q[2])).reverse())};
         }
         const h=point?vec(point,'pvec')[2]:null;
         fs.push({fin:fin.index,loop:loop.index,face:face.index,surface:S0.index,sense:fin.values.sense,
                  vertex:vertex?.index??null,point:point?.index??null,
                  isChartSupport:B.some(q=>q===S0),pointPlane:h?off(h):null,pointEqualsLIMIT:h?terms.map(([,v])=>eq(trip(h),trip(v[2]))):null,
                  curveSlot:cs.start,auxiliary:p?[p.index,p.name]:null,uv});
      }
   }
   rows.push({intersection:i,chart:C.index,data:D.index,plane:B[0].index,spline:B[1].index,owner:owner?.index??null,
              ownerType:owner?.name??null,edgeBacklinks:allEdges.map(z=>z.index),body:body?.index??null,limits:obs,fin:fs});
 }
 return {rows};
}""")
