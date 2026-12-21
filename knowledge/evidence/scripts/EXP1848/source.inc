function geometry(f,N,edges,ownedFaces,body,bytes){
  const power=1n<<1074n;
  const value=Buffer.allocUnsafe(8);
  function integer(x){
    assert(Number.isFinite(x));
    value.writeDoubleLE(x);
    const u=value.readBigUInt64LE(),e=Number(u>>52n&2047n),m=u&((1n<<52n)-1n);
    return ((u>>63n)?-1n:1n)*(e?(m+(1n<<52n))<<BigInt(e-1):m);
  }
  assert(!f.g.header.littleEndian);
  const span=new Map(f.g.spans.map(s=>[s.node+':'+s.label,s]));
  function numbers(n,k,size){
    const s=span.get(n?.index+':'+n?.name+'.'+k);
    assert(s&&(s.kind==='v'||s.kind==='f')&&s.end-s.start===size*8&&n.start<=s.start&&s.end<=n.end&&s.start>=0&&s.end<=bytes.length);
    const a=Array.isArray(n.values[k])?n.values[k]:[n.values[k]];
    assert(a.length===size&&a.every((x,j)=>Number.isFinite(x)&&Object.is(x,bytes.readDoubleBE(s.start+j*8))));
    return a.map(integer);
  }
  const vec=(n,k)=>numbers(n,k,3), real=(n,k)=>numbers(n,k,1)[0];
  const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n), sub=(a,b)=>a.map((x,i)=>x-b[i]);
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const eq=(a,b)=>a.every((x,i)=>x===b[i]), sq=a=>dot(a,a), unit=(a,b)=>sq(a)===power**2n&&sq(b)===power**2n&&dot(a,b)===0n;
  function point(fin){
    const v=N.get(fin.values.vertex),q=N.get(v?.values.point);
    if(fin.values.vertex===0)return null;
    assert(v?.name==='VERTEX'&&v.values.owner===body.index&&q?.name==='POINT'&&q.values.owner===v.index);
    return {i:v.index,p:q.index,v:vec(q,'pvec')};
  }
  function powerBin(n,d){
    assert(n>0n&&d>0n);
    let a=Math.floor((n.toString(2).length-d.toString(2).length)/2);
    function below(k){return k<0?(n<<BigInt(-2*k))<d:n<(d<<BigInt(2*k));}
    while(below(a))a--;
    while(!below(a+1))a++;
    return a;
  }
  function narrow(node,key){
    const s=span.get(node.index+':'+node.name+'.'+key);
    if(!s){assert(!Object.hasOwn(node.values,key));return 'omitted';}
    assert(s.kind==='f'&&s.end-s.start===8&&node.start<=s.start&&s.end<=node.end);
    const w=bytes.readBigUInt64BE(s.start),v=bytes.readDoubleBE(s.start);
    assert(Object.is(node.values[key],w===0xc2bc928f996e0000n?null:v));
    return w===0xc2bc928f996e0000n?'literalNull':v>0&&Number.isFinite(v)?'positive':'otherWord';
  }
  function line(P,L){
    const W=sub(P,vec(L,'pvec')),D=vec(L,'direction'),DD=sq(D);
    if(!DD)return {result:'zeroDirection'};
    const x=sq(cross(W,D));
    assert(x===sq(W)*DD-dot(W,D)**2n);
    return x?{result:'off',bin:powerBin(x,DD*power**2n)}:{result:'exact'};
  }
  function plane(P,S){
    const W=sub(P,vec(S,'pvec')), A=vec(S,'normal'), AA=sq(A);
    if(!AA)return {result:'zeroNormal'};
    const w=dot(W,A);
    assert(w===dot(P,A)-dot(vec(S,'pvec'),A));
    return w?{result:'off',bin:powerBin(w*w,AA*power**2n),sign:w>0n?1:-1}:{result:'exact'};
  }
  function circle(P,C){
    const O=vec(C,'centre'),A=vec(C,'normal'),X=vec(C,'x_axis'),R=real(C,'radius'),W=sub(P,O);
    if(!unit(A,X)||R<=0n)return {result:'noExactUnitFrameOrRadius'};
    const v=dot(W,A),q=sq(W);
    return v||q!==R*R?{result:'off'}:{result:'exact'};
  }
  function cyl(P,C){
    const O=vec(C,'pvec'),A=vec(C,'axis'),X=vec(C,'x_axis'),R=real(C,'radius'),W=sub(P,O);
    if(!unit(A,X)||R<=0n)return {result:'noExactUnitFrameOrRadius'};
    return sq(cross(W,A))===R*R*power**2n?{result:'exact'}:{result:'off'};
  }
  const surfaces={PLANE:plane,CYLINDER:cyl};
  const curves={LINE:line,CIRCLE:circle};
  const stats={}, cof={}, faceMap=new Map(), clashes=[], priorHits={};
  const add=k=>stats[k]=(stats[k]??0)+1;
  const split=(M,key,r)=>((M[key]??={})[r]=(M[key][r]??0)+1);
  for(const q of ownedFaces){const s=N.get(q.values.surface);assert(s);split(cof,'faces',s.name);faceMap.set(q.index,{id:q.index,name:s.name,nativeId:q.values.node_id,checked:0,missed:0,unresolved:0});}
  function addmiss(e,F,V,s,r,scope){
    const given=narrow(e,'tolerance'),vt=narrow(N.get(V.i),'tolerance'),ft=F?narrow(F,'tolerance'):null;
    clashes.push({edge:e.index,nativeEdgeId:e.values.node_id,face:F?.index??null,vertex:V.i,point:V.p,carrier:s.index,kind:s.name,scope,edgePrecision:given,vertexPrecision:vt,facePrecision:ft,axisDistancePowerBin:r.bin??null,sign:r.sign??null});
  }
  for(const e of edges){
    const f0=N.get(e.values.fin),f1=N.get(f0.values.other);
    assert(f1.values.other===f0.index&&f0.values.edge===e.index&&f1.values.edge===e.index);
    assert(['+','-'].includes(f0.values.sense)&&['+','-'].includes(f1.values.sense));
    const points=[point(f1),point(f0)];
    const c=N.get(e.values.curve),b=c?.name==='TRIMMED_CURVE'?N.get(c.values.basis_curve):c;
    split(cof,'edgePrimary',c?.name??'literalNull');
    split(cof,'edgeBasis',b?.name??'none');
    assert((points[0]===null)===(points[1]===null));
    if(points[0]!==null){
      if(b&&Object.hasOwn(curves,b.name)){
        for(const P of points){
          const r=curves[b.name](P.v,b);add('primary '+b.name+' '+r.result);
          if(r.result==='off')addmiss(e,null,P,b,r,'primary EDGE');
        }
      }
      if(c?.name==='TRIMMED_CURVE'){
        assert(c.values.owner===e.index&&b);
        const raw=[vec(c,'point_1'),vec(c,'point_2')];
        const direct=raw.every((p,i)=>eq(p,points[i].v));
        const rev=raw.every((p,i)=>eq(p,points[1-i].v));
        add('primary trim ends '+(direct&&rev?'both':direct?'direct copy':rev?'reverse copy':'no pair match'));
      }
    }else add('vertexless edges');
    for(const [j,q] of [f0,f1].entries()){
      const l=N.get(q.values.loop), F=N.get(l?.values.face),S=N.get(F?.values.surface);
      assert(l?.name==='LOOP'&&F?.name==='FACE'&&faceMap.has(F.index)&&S);
      const fRecord=faceMap.get(F.index), own=N.get(q.values.curve);
      if(own)split(cof,'sideCurve',own.name);
      const a=points[1-j], z=points[j], endOfTraversal=[z,a];
      if(!a){add('vertexless face-edge uses');fRecord.unresolved++;continue;}
      if(own?.name==='TRIMMED_CURVE'){
        assert(own.values.owner===q.index);
        const c0=vec(own,'point_1'),c1=vec(own,'point_2');
        add('FIN trim ends '+(eq(c0,z.v)&&eq(c1,a.v)?'own identified order':eq(c0,a.v)&&eq(c1,z.v)?'opposite identified order':'no pair match'));
      }
      if(Object.hasOwn(surfaces,S.name)){
        for(const [i,V] of endOfTraversal.entries()){
          const r=surfaces[S.name](V.v,S);add('face '+S.name+' '+r.result);
          if(r.result==='off'){addmiss(e,F,V,S,r,'adjacent FACE');fRecord.missed++;}
          else if(r.result==='exact')fRecord.checked++;
          else fRecord.unresolved++;
          if([5554,5848,6847].includes(e.index)){
            (priorHits[e.index]??=[]).push([e.index,q.index,F.index,S.index,V.i,r.result,r.sign??0,q.values.sense,i]);
          }
        }
      }else fRecord.unresolved+=2;
    }
  }
  const faceVerdicts={};
  for(const F of faceMap.values())split(faceVerdicts,F.name,F.missed?'a retained endpoint misses':F.unresolved?'some boundary cases remain':'all checked endpoint uses lie on the complete support');
  assert(ownedFaces.length===529&&edges.length===1502&&faceMap.size===529);
  return {stats,counts:cof,faceVerdicts,offUses:clashes,priorHits};
}
