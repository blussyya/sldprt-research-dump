function opposite(xt,g,N,bodies,id){
  const F=N.get(id),shell=N.get(F.values.shell);
  assert(F.type===14&&shell.type===13&&bodies.length===1);
  const spans=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
  assert(!g.header.littleEndian);
  function p(n,k){
    const s=spans.get(n.index+':'+n.name+'.'+k),lo=xt.readInt16BE(s.start);
    assert(s.kind==='p'&&lo!==0&&s.end-s.start===(lo>0?2:4));
    const v=lo>0?lo-1:xt.readInt16BE(s.start+2)*32767-lo-1;
    assert.equal(v,n.values[k]);if(v===0)assert(lo===1);return v;
  }
  function raw(n,k,width=3){
    const s=spans.get(n.index+':'+n.name+'.'+k),v=[n.values[k]].flat();
    assert(v.length===width&&s.end-s.start===8*width);
    return v.map((x,i)=>{
      assert(Number.isFinite(x)&&Object.is(x,xt.readDoubleBE(s.start+8*i)));return exact(x);
    });
  }
  const surface=N.get(p(F,'surface'));
  assert(surface.type===50);
  const U=raw(surface,'normal'),O=raw(surface,'pvec'),one=1n<<1074n;
  const norm=x=>dot(x,x),zero=x=>!x.some(Boolean);
  assert(!zero(U));
  function bin(n,d){
    if(!n)return null;
    if(n<0n)n=-n;
    let k=n.toString(2).length-d.toString(2).length;
    if(k>=0?n<d<<BigInt(k):n<<BigInt(-k)<d)k--;
    return k;
  }
  const endpointDot=new Map(), centreDot=new Map();
  function point(v){
    if(!v)return null;
    const n=N.get(v),P=N.get(p(n,'point'));
    assert(n.type===18&&p(n,'owner')===bodies[0].index&&P?.type===29&&p(P,'owner')===n.index);
    const x=raw(P,'pvec'),w=dot(U,subtract(x,O));
    assert(!endpointDot.has(v)||endpointDot.get(v)===w);endpointDot.set(v,w);
    return {v,P:P.index,x,w,planeSide:sign(w),planeDistanceSquaredBin:bin(w*w,norm(U)*one*one)};
  }
  const loops=[],visited=new Set();
  function precision(n,k){
    const s=spans.get(n.index+':'+n.name+'.'+k);
    if(!s)return {state:'omitted',id:n.index};
    assert(s.kind==='f'&&s.end-s.start===8);
    const w=xt.readBigUInt64BE(s.start),units=xt.readDoubleBE(s.start);
    assert(Number.isFinite(units));
    const state=w===0xc2bc928f996e0000n?'literalNull':units>0?'positive':units===0?'zero':'other';
    return {state,id:n.index,span:[s.start,s.end],bits:w.toString(16).padStart(16,'0')};
  }
  function compare(res,w){
    if(w.state!=='positive')return w.state;
    const v=exact(xt.readDoubleBE(w.span[0]));return sign(res*res-norm(U)*v*v);
  }
  const facePrecision=precision(F,'tolerance'),bodyLinear=precision(bodies[0],'res_linear');

  const shellOwner=n=>p(n,'body')||p(N.get(p(n,'region')),'body');
  assert(shellOwner(shell)===bodies[0].index);
  const count={};const add=k=>count[k]=(count[k]??0)+1;
  for(let i=p(F,'loop');i;){
    const L=N.get(i);assert(L.type===15&&p(L,'face')===F.index&&!visited.has(i));visited.add(i);
    const j0=p(L,'fin'),seen=new Set(),uses=[];assert(j0);
    for(let j=j0;;){
      const f=N.get(j),fw=N.get(p(f,'forward')),e=N.get(p(f,'edge')),peer=N.get(p(f,'other'));
      assert(!seen.has(j)&&f.type===17&&fw.type===17&&p(f,'loop')===i&&p(fw,'backward')===j);
      assert(e.type===16&&peer.type===17&&p(peer,'other')===j&&p(peer,'edge')===e.index&&p(e,'owner')===bodies[0].index);
      assert(p(f,'curve')===0&&p(peer,'curve')===0);
      assert([j,peer.index].includes(p(e,'fin'))&&sense(f.values.sense)===-sense(peer.values.sense));
      seen.add(j);
      const c=N.get(p(e,'curve')),a=point(p(peer,'vertex')),b=point(p(f,'vertex'));
      const L2=N.get(p(peer,'loop')),F2=N.get(p(L2,'face')),S2=N.get(p(F2,'surface'));
      assert(L2.type===15&&F2.type===14&&shellOwner(N.get(p(F2,'shell')))===bodies[0].index);
      const ep=precision(e,'tolerance');
      const entry={fin:j,peer:peer.index,edge:e.index,savedEdge:e.values.node_id,curve:c.index,kind:c.name,curveOwner:p(c,'owner'),
        finSense:f.values.sense,curveSense:c.values.sense,peerFace:F2.index,peerFaceSavedId:F2.values.node_id,peerSupport:S2.name};
      let winding=null;
      if(c.type===31){
        const C=raw(c,'centre'),n=raw(c,'normal'),x=raw(c,'x_axis'),[r]=raw(c,'radius',1);
        const side=dot(U,subtract(C,O)),parallel=zero(cross(n,U)),frame=!zero(n)&&!zero(x)&&dot(n,x)===0n&&r>0n;
        assert(!centreDot.has(c.index)||centreDot.get(c.index)===side);centreDot.set(c.index,side);
        entry.carrier={normalParallel:parallel,centrePlaneSide:sign(side),frame,
                       ifParallelSquaredPlaneDistanceMetre2Bin:parallel?bin(side*side,norm(U)*one*one):null};
        if(parallel&&side){
           entry.carrier.faceWordComparison=compare(side,facePrecision);
           entry.carrier.edgeWordComparison=compare(side,ep);
           entry.carrier.bodyLinearSeparateComparison=compare(side,bodyLinear);
        }
        if(parallel&&frame&&!a&&!b&&p(f,'forward')===j&&p(f,'backward')===j){
          winding=sign(dot(U,n))*sense(f.values.sense)*sense(c.values.sense)*sense(F.values.sense)*sense(surface.values.sense);
        }
        for(const v of [a,b].filter(Boolean)){
          const d=subtract(v.x,C),plane=dot(n,d),radial=norm(cross(d,n))-r*r*norm(n);
          v.circlePlaneSide=sign(plane);v.circleRadialSide=sign(radial);
        }
      }else if(c.type===30){
        const C=raw(c,'pvec'),d=raw(c,'direction');assert(!zero(d));
        for(const v of [a,b].filter(Boolean)){
           v.lineExact=zero(cross(subtract(v.x,C),d));
        }
      }
      entry.points=[a,b].map(q=>{
        if(!q)return null;
        const {x,w,...out}=q;add(c.name+':pointPlane:'+q.planeSide);
        if(c.type===31)add(c.name+':pointCircle:'+((q.circlePlaneSide||q.circleRadialSide)?'miss':'exact'));
        if(c.type===30)add(c.name+':pointLine:'+(q.lineExact?'exact':'miss'));
        if(w){
          const vp=precision(N.get(q.v),'tolerance');
          out.precision={edge:ep.state,vertex:vp.state,face:facePrecision.state};
          out.squaredPlaneDistanceVsNativeWord={edge:compare(w,ep),vertex:compare(w,vp),face:compare(w,facePrecision),bodyLinearSeparate:compare(w,bodyLinear)};
        }
        return out;
      });
      if(winding!==null)entry.savedFullRingWinding=winding;
      uses.push(entry);
      j=fw.index;if(j===j0)break;
    }
    assert.equal(seen.size,g.nodes.filter(n=>n.type===17&&n.values.loop===i).length);
    assert(uses.every((u,j)=>u.points[1]?.v===uses[(j+1)%uses.length].points[0]?.v));
    loops.push({loop:i,uses});i=p(L,'next');
  }
  assert.equal(visited.size,g.nodes.filter(n=>n.type===15&&n.values.face===F.index).length);
  const nonzero=[...endpointDot.values()].filter(x=>x!==0n);
  return {face:F.index,savedFace:F.values.node_id,surface:surface.index,faceSense:F.values.sense,planeSense:surface.values.sense,
          uniqueEndpoints:endpointDot.size,uniqueOffPlaneEndpoints:nonzero.length,numberOfDistinctNonzeroDotValues:new Set(nonzero).size,
          allNonzeroSameSign:new Set(nonzero.map(sign)).size===1,
          count,facePrecision,bodyLinearSeparate:bodyLinear,loops};
}
