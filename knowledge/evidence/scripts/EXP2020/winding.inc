function certifyWinding(N,B,face,surface,loop,A,O,lines,pair,circles){
 const ax=A.findIndex(x=>abs(x)===unit);
 assert(ax>=0 && A.every((x,j)=>j===ax||!x));
 const uv=[(ax+1)%3,(ax+2)%3],sorted=[...uv].sort((a,b)=>a-b);
 const byV=new Map();
 for(const [i,l] of lines.entries())for(const v of [l.pointA,l.pointB]){
  assert(!byV.has(v));byV.set(v,pair[i].box);
 }
 const crossBox=(S,T,normal)=>{
  const get=(b,j,k)=>b[sorted.indexOf(j)][k]-2n*O[j];
  const values=[];
  for(const i of [0,1])for(const j of [0,1])for(const k of [0,1])for(const l of [0,1]){
   values.push(BigInt(normal)*(get(S,uv[0],i)*get(T,uv[1],l)-get(S,uv[1],j)*get(T,uv[0],k)));
  }
  const lo=values.reduce(lower),hi=values.reduce(upper);
  return lo>0n?1:hi<0n?-1:0;
 };
 const wrappers=[...N.values()].filter(x=>x.name==='TRIMMED_CURVE'||x.name==='SP_CURVE');
 const scope=new Set([B.index,face.index,surface.index,loop.index]);
 for(const q of [...circles,...lines])for(const id of [q.edge,q.curve,q.fin,q.opposed,q.a,q.b])scope.add(id);
 const scopedAttrs=[...N.values()].filter(x=>x.name==='ATTRIBUTE'&&scope.has(x.values.owner));
 const curves=new Set([...circles,...lines].map(q=>q.curve));
 const literalExact=(a,b)=>a.name==='CIRCLE'&&b.name==='CIRCLE'&&['centre','normal','x_axis','radius','sense'].every(k=>
   Array.isArray(a.values[k])?Array.isArray(b.values[k])&&a.values[k].length===b.values[k].length&&
      a.values[k].every((v,j)=>Object.is(v,b.values[k][j])):Object.is(a.values[k],b.values[k]));
 const duplicates=[...N.values()].filter(x=>!curves.has(x.index)&&circles.some(c=>literalExact(x,N.get(c.curve))));
 const duplicateIndex=new Set(duplicates.map(x=>x.index));
 const duplicateScopedWrappers=wrappers.filter(w=>w.pointers.some(x=>
      (x.field==='basis_curve'||x.field==='original')&&duplicateIndex.has(x.target)));
 const exposed=wrappers.filter(w=>w.pointers.some(x=>
   (x.field==='basis_curve'||x.field==='original')&&curves.has(x.target)||
   (x.field==='owner'||x.field==='geometric_owner')&&scope.has(x.target)||
   x.field==='surface'&&x.target===surface.index));
 const aux=[...N.values()].filter(x=>x.name==='GEOMETRIC_OWNER'&&
  (scope.has(x.values.owner)||curves.has(x.values.shared_geometry)));
 const ringInfo=circles.map(c=>{
   const n=sign(c.normal[ax]);assert(n&&c.normal.every((x,j)=>j===ax||!x));
   const s=byV.get(c.a),t=byV.get(c.b);assert(s&&t&&s!==t);
   const own=crossBox(s,t,n),reversed=crossBox(t,s,n);
   const axial=crossBox(s,t,sign(A[ax]));
   assert(reversed===-own);
   const literal=sign(dot(cross(sub(c.P,c.C),sub(c.Q,c.C)),c.normal));
   assert(own===literal);
   const node=N.get(c.curve),edge=N.get(c.edge),u=N.get(c.fin),v=N.get(c.opposed);
   assert(node.name==='CIRCLE'&&edge.values.curve===node.index&&u.values.other===v.index&&v.values.other===u.index);
   assert(!u.values.curve&&!v.values.curve&&u.values.vertex&&v.values.vertex);
   const hasFixedParameter=[node,edge,u,v].some(x=>Object.keys(x.values).some(k=>/^(?:parm|param|start|end|limit)(?:_|$)/.test(k)));
   const directed=own*c.order;
   const arc=directed>0?'minor':directed<0?'major':'ambiguous';
   return {edge:edge.index,curve:node.index,axisCross:axial,normalCross:own,order:c.order,
     directed,simpleArc:arc,reversedSenseClass:directed>0?'major':directed<0?'minor':'ambiguous',
     directFiniteParameterField:hasFixedParameter,auxiliaryFINCurves:[u.values.curve,v.values.curve],
     circleGeometricOwner:node.values.geometric_owner??null};
 });
 assert(ringInfo[0].axisCross===-ringInfo[1].axisCross);
 return {ringInfo,auxiliaryGeometry:aux.map(x=>x.index),typedAlternates:exposed.map(x=>[x.index,x.name]),
   typedInventory:{trim:wrappers.filter(x=>x.name==='TRIMMED_CURVE').length,pcurve:wrappers.filter(x=>x.name==='SP_CURVE').length},
   duplicateCircleCount:duplicates.length, duplicateScopedWrappers:duplicateScopedWrappers.length,
   attachedAttributes:scopedAttrs.length};
}
