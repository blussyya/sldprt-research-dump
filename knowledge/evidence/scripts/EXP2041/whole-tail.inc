 assert(top.regions===2&&top.shells===2&&top.vertices===0&&!Object.keys(top.failures).length);
 assert(top.regionShells.length===2&&top.regionShells.every(r=>r[1]===1&&r[2][0]===1&&r[2][1]===null));
 assert(top.rosters.bodyVertices[0]===0&&top.rosters.bodyVertices[1]===null);
 assert(top.faceRosters.map(([,r])=>r.map(([,n,c])=>{assert(n===c[0]&&c[1]===null);return n;}).join(',')).sort().join(';')===`0,${faces.length};${faces.length},0`);
 const cap=faces.filter(f=>f.surface==='plane'),walls=faces.filter(f=>f.surface==='cylinder');
 assert(walls.length+cap.length===faces.length);
 const A=raw(S(walls[0]),'axis'),base=O(walls[0]);
 assert(sq(A)===units);
 const checkunit=(x,y)=>sq(x)===units&&sq(y)===units&&dot(x,y)===0n;
 const U=exact(1), marks=new Map(), visits=new Map(), rings=new Map(), rows=[];
 for(const f of faces){
  const isPlane=f.surface==='plane',s=S(f),C=O(f),n=isPlane?raw(s,'normal'):raw(s,'axis');
  assert(checkunit(n,raw(s,'x_axis'))&&zero(cross(n,A)));
  if(!isPlane)assert(zero(cross(subtract(C,base),A)));
  const components=framed(f);
  assert(components.every(q=>q.length===1)&&[1,2].includes(components.length)&&(isPlane||components.length===2));
  const rr=components.map(([j])=>{
   const [r]=raw(j.c,'radius',1),u=circle(j,A,r,base);
   assert(!u.A&&!u.B&&!u.a&&!u.b);
   const entry={...u,r,face:f.face,z:dot(subtract(u.C,base),A),
       normalDistance:dot(subtract(u.C,C),n),winding:sign(dot(u.n,n))*u.sg};
   if(!visits.has(j.e))visits.set(j.e,[]);
   visits.get(j.e).push(entry);
   if(rings.has(j.e)){const v=rings.get(j.e);assert(v.r===r&&v.z===entry.z&&v.c.index===u.c.index);}
   else rings.set(j.e,entry);
   return entry;
  });
  const senseF=signOfFace(f);
  if(!isPlane){
   const [r]=raw(s,'radius',1);
   assert(rr.every(x=>x.r===r));
   const [a,b]=rr.slice().sort((a,b)=>sign(dot(subtract(a.C,b.C),n)));
   assert(dot(subtract(b.C,a.C),n)>0n&&a.winding===senseF&&b.winding===-senseF);
  }
  rows.push({f,n,rr,senseF,s});
 }
 assert(visits.size===M.edges.size&&top.edges===M.edges.size&&top.roles.twoAttachedFINs===M.edges.size&&rings.size===M.edges.size);
 assert([...visits.values()].every(([a,b,...r])=>b&&!r.length&&a.f===b.q&&b.f===a.q&&a.face!==b.face));
 assert(g.nodes.filter(n=>n.type===17).length===2*rings.size&&g.nodes.filter(n=>n.type===15).length===2*rings.size);
 const levels=[...new Set([...rings.values()].map(r=>r.z))].sort((a,b)=>sign(a-b));
 const bin=(n,d)=>{
   if(!n)return null;n=n<0n?-n:n;let k=n.toString(2).length-d.toString(2).length;
   if(k<0?(n<<BigInt(-k))<d:n<(d<<BigInt(k)))k--;return [k,k+1];
 };
 return {levels:levels.length,radialLaws:rows.filter(u=>u.f.surface==='cylinder').length,
   faceRoster:rows.map(({f,n,rr,senseF,s})=>{
    let split=null;
    if(f.surface==='plane'&&rr.length===2){
     const [a,b]=rr;
     const dz=b.z-a.z;
     const nDifference=dot(subtract(b.C,a.C),n);
     assert(nDifference===b.normalDistance-a.normalDistance&&nDifference===BigInt(sign(dot(n,A)))*dz);
     if(dz!==0n){
      assert(!zero(subtract(a.C,b.C))&&zero(cross(subtract(a.C,b.C),n))&&a.r>0n&&b.r>0n);
      assert(dot(subtract(b.C,a.C),n.map(v=>-v))===-nDifference);
      split={strictParallelRimPlaneSeparationMetres:bin(dz,U*U),signed:+sign(dz),noSharedPlane:true};
     }
    }
    return {rawFace:f.face,savedFace:f.stored,support:s.index,type:f.surface,senseF,split,
      rings:rr.map(j=>({edge:j.e,fin:j.f,peer:j.q,circle:j.c.index,level:levels.indexOf(j.z),winding:j.winding,
                       planeGap:f.surface==='plane'?bin(j.normalDistance,U*U):null,planeGapSign:f.surface==='plane'?sign(j.normalDistance):null}))};
   })};
}
