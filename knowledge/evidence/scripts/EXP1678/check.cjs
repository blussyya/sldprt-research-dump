const evidence=JSON.parse(fs.readFileSync(process.env.OLD));
const expected=(Array.isArray(evidence)?evidence:evidence.rows??evidence.bodies??evidence.mixedRows).find(r=>r.body===1126);
assert(expected&&!expected.strictRefusal&&expected.proofEdges.length===12&&expected.rawOwnedEdges===16);
function radialGapBin(R,a,b){
 assert(R>0n&&a>=0n&&b>0n&&a<R*R*b);
 function atLeast(k){
  const magnitude=k+1074;
  if(magnitude>=0){
   const v=R-(1n<<BigInt(magnitude));
   return v>=0n&&a<=v*v*b;
  }
  const scale=1n<<BigInt(-magnitude),v=R*scale-1n;
  return v>=0n&&a*scale*scale<=v*v*b;
 }
 let k=-60;
 while(!atLeast(k))k--;
 while(atLeast(k+1))k++;
 assert(atLeast(k)&&!atLeast(k+1));
 return [k,k+1];
}
function reduced(n,d){
 let a=n,b=d;
 while(b)[a,b]=[b,a%b];
 return [String(n/a),String(d/a)];
}
const out=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw);
 if(h!==expected.h)continue;
 const q=proof.get(h);assert(q?.sel?.selected===0&&q.code===16000);
 const M=graph(raw,q),p0=M.sourceParsed,N=new Map(p0.nodes.map(n=>[n.index,n]));
 const B=N.get(expected.body),active=M.faces.filter(f=>f.body===B.index);
 assert(B?.name==='BODY'&&B.values.body_type===3&&active.length===5);
 assert(L.bodies(p0).find(x=>x.ptr===B.index)?.member===1);
 const own=p0.nodes.filter(n=>n.name==='EDGE'&&n.values.owner===B.index);
 assert.equal(own.length,16);
 const circles=own.filter(e=>N.get(e.values.curve)?.name==='CIRCLE');
 assert.equal(circles.length,4);
 const bbox=(n,d)=>n===0n?null:ratioBin(n,d);
 const sgn=x=>x<0n?-1:x>0n?1:0;
 const diffRadius=(a,b)=>({storedRadiusSquaredDifferenceSign:sgn(a-b)});
 for(const e of circles){
   const C=N.get(e.values.curve),c=C.values,ringR=exact(c.radius),O=vec(c.centre),A=vec(c.normal),X=vec(c.x_axis);
   const n2=dot(A,A),x2=dot(X,X),orth=dot(A,X)===0n;
   assert(n2>0n&&x2>0n&&ringR>0n);
   const p=N.get(e.values.fin),m=N.get(p?.values.other);
   assert(C.values.owner===e.index&&p?.name==='FIN'&&m?.name==='FIN'&&p.values.sense==='+'&&m.values.sense==='-'&&
     p.values.edge===e.index&&m.values.edge===e.index&&m.values.other===p.index&&!p.values.curve&&!m.values.curve);
   const unit2=unit*unit, R2=ringR*ringR;
   const ends=[m,p].map(f=>{
      const v=N.get(f.values.vertex),point=N.get(v?.values.point);
      assert(v?.name==='VERTEX'&&v.values.owner===B.index&&point?.name==='POINT'&&point.values.owner===v.index);
      return {v:v.index,p:vec(point.values.pvec)};
   });
   assert(ends[0].v!==ends[1].v);
   const faces=[p,m].flatMap(f=>{
      if(!f.values.loop){assert(!f.values.forward&&!f.values.backward);return [];}
      const l=N.get(f.values.loop),a=N.get(l?.values.face),s=N.get(a?.values.surface);
      assert(l?.name==='LOOP'&&a?.name==='FACE'&&[a.values.shell,a.values.front_shell].some(i=>N.get(i)?.values.body===B.index));
      assert(N.get(f.values.forward)?.values.backward===f.index&&N.get(f.values.backward)?.values.forward===f.index);
      assert(expected.faces.some(g=>g.face===a.index));
      const n=vec(s.name==='PLANE'?s.values.normal:s.values.axis),Q=vec(s.values.pvec),dn=dot(n,n);
      assert(dn>0n);
      if(s.name==='PLANE'){
        return [{kind:s.name,face:a.index,support:s.index,fin:f.index,ringNormalParallel:zero(cross(n,A)),
           ringCentrePlaneBin:bbox(dot(sub(O,Q),n)**2n,dn*unit2),
           endpoints:ends.map(y=>bbox(dot(sub(y.p,Q),n)**2n,dn*unit2))}];
      }
      assert(s.name==='CYLINDER');
      const radius=exact(s.values.radius),r2=radius*radius,ref=vec(s.values.x_axis);
      const cylinderFrameExact=dn===unit2&&dot(ref,ref)===unit2&&dot(ref,n)===0n;
      return [{kind:s.name,face:a.index,support:s.index,fin:f.index,ringNormalParallel:zero(cross(n,A)),
        cylinderFrameExact,ringCentreOnAxis:zero(cross(sub(O,Q),n)),...diffRadius(R2,r2),
        endpoints:ends.map(y=>{const k=cross(sub(y.p,Q),n);return sgn(dot(k,k)-r2*dn);})}];
   });
   assert(faces.length===1&&faces[0].kind==='CYLINDER'&&faces[0].cylinderFrameExact&&faces[0].ringNormalParallel&&faces[0].ringCentreOnAxis&&
      faces[0].storedRadiusSquaredDifferenceSign===0&&faces[0].endpoints.every(k=>k===-1));
   assert(n2===unit2&&x2===unit2&&orth);
   const ep=ends.map(y=>{
      const d=sub(y.p,O),plane=dot(d,A),p2=dot(d,d),radialSquare=p2*n2-plane*plane;
      assert(plane===0n);
      return {vertex:y.v,planeBin:bbox(plane*plane,n2*unit2),projectedRadiusDifferenceSign:sgn(radialSquare-R2*n2),
             projectedRadiusSquareOverStoredRadiusSquared:reduced(radialSquare,R2*n2),
             inwardRadialGapPow2M:radialGapBin(ringR,radialSquare,n2)};
   });
   out.push({h,code:q.code,config:q.sel.selected,body:B.index,edge:e.index,circle:C.index,curveSense:c.sense,
     literalFrame:{normalUnit:n2===unit2,xAxisUnit:x2===unit2,orthogonal:orth},endpoints:ep,faces});
 }
 break;
}
assert.equal(out.length,4);
console.log(JSON.stringify(out));
