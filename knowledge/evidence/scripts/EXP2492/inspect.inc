 const pin=pinned.get(h);
 assert(pin&&pin.group===group&&pin.code===q.code&&pin.cfg===cfg&&pin.stream===d.indexOf(e)&&pin.expandedDigest===sha(bytes));
 const get=(n,k)=>N.get(ptr(n,k));
 const A=g.header.littleEndian?'LE':'BE';
 function ints(n,k,w){
    const s=suffix(n,k);
    if(!s)return null;
    const v=[n.values[k]].flat();
    assert(s.start>=n.start&&s.end<=n.end&&s.end-s.start===w*v.length);
    const fn=w===1?'readInt8':'readInt'+(w*8)+A;
    return {span:[s.start,s.end],v:v.map((x,i)=>{
       const f=bytes[fn](s.start+w*i);
       assert(typeof x==='boolean'?f===Number(x):x===f);
       return f;
    })};
 }
 function f64(n,k){
    const s=suffix(n,k);
    if(!s)return null;
    const v=[n.values[k]].flat();
    assert(s.start>=n.start&&s.end<=n.end&&s.end-s.start===8*v.length);
    return {span:[s.start,s.end],values:v.map((x,i)=>{
       const y=Buffer.from(bytes.subarray(s.start+8*i,s.start+8*i+8));
       if(A==='LE')y.reverse();
       if(y.toString('hex')===nullword){assert(x===null);return null;}
       const q=y.readDoubleBE(0);assert(Object.is(x,q));return q;
    }),digest:sha(bytes.subarray(s.start,s.end))};
 }
 const direct=new Map(),loose=[];
 for(const edge of g.nodes.filter(n=>n.name==='EDGE')){
    const c=get(edge,'curve'),u=get(c,'nurbs');
    if(c?.name!=='B_CURVE')continue;
    const ob=get(edge,'owner');assert(ob?.name==='BODY');
    if(u?.name!=='NURBS_CURVE'){loose.push([edge.index,c.index,ptr(c,'nurbs'),u?.name??null]);continue;}
    if(!direct.has(u.index))direct.set(u.index,[]);
    direct.get(u.index).push([edge.index,c.index,ob.index,ptr(c,'owner')]);
 }
 const result=[];
 for(const [i,links] of [...direct].sort(([x],[y])=>x-y)){
   const n=N.get(i),vs=get(n,'bspline_vertices'),t=get(n,'knots'),m=get(n,'knot_mult');
   const fields=['degree','vertex_dim','n_vertices','n_knots','periodic','rational'];
   const F=Object.fromEntries(fields.map((k,j)=>[k,ints(n,k,[2,2,4,4,1,1][j])]));
   const row={node:i,links,values:fields.map(k=>F[k]?.v[0]??null),handles:[vs?.index??null,t?.index??null,m?.index??null]};
   const finish=(state,extra={})=>result.push({...row,...extra,state});
   if(vs?.type!==45||t?.type!==128||m?.type!==127||fields.some(k=>!F[k])){finish('attachment withheld');continue;}
   const [p,w,c,nk,pf,rf]=row.values,V=f64(vs,'vertices'),T=f64(t,'knots'),M=ints(m,'mult',2);
   if(!V||!T||!M){finish('physical array withheld');continue;}
   row.arrays=[V.span,T.span,M.span];
   row.arrayDigest=[V.digest,T.digest,sha(bytes.subarray(...M.span))];
   row.counts=[V.values.length,T.values.length,M.v.length];
   if(![pf,rf].every(x=>x===0||x===1)||p<1||c<=p||w!==3+rf||V.values.length!==w*c||nk<2||
      nk>T.values.length||T.values.length!==M.v.length){finish('dimension or physical count withheld');continue;}
   if(V.values.some(x=>!Number.isFinite(x))||T.values.slice(0,nk).some(x=>!Number.isFinite(x))||
      T.values.slice(1,nk).some((x,j)=>x<=T.values[j])||M.v.slice(0,nk).some(x=>x<1||x>p+1)){
      finish('nonfinite, unordered or unsupported counted prefix');continue;
   }
   row.rationalPositiveWeights=rf?V.values.filter((_,j)=>j%w===w-1).every(x=>x>0):null;
   row.tailKinds=T.values.slice(nk).map((x,j)=>[(x===null?'literal null':x===0?'zero':'nonzero'),M.v[nk+j]]);
   const max=M.v.slice(0,nk).reduce((a,b)=>a+b,0);
   row.multiplicityTotal=max;
   row.countedMultiplicityRule=max===c+p+1;
   if(!row.countedMultiplicityRule||row.tailKinds.some(([s,j])=>s==='nonzero'||j!==0)){
      finish('logical extent withheld');continue;
   }
   const cspan=F.n_knots.span[0];
   row.shiftedMatches=[-4,-2,2,4].map(dx=>cspan+dx>=n.start&&cspan+dx+4<=n.end&&bytes['readInt32'+A](cspan+dx)===nk);
   finish('checked typed 3D counted prefix');
 }
 out.push({h,group,code:q.code,cfg,expandedDigest:pin.expandedDigest,stream:pin.stream,endian:A,loose,result});
