function opposite(xt,g,N,bodies){
  const F=N.get(1112),partner=N.get(1564),shell=N.get(F.values.shell);
  assert(F.type===14&&partner.type===14&&shell.type===13&&bodies.length===1);
  const spans=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
  assert(!g.header.littleEndian);
  function p(n,k){
    const s=spans.get(n.index+':'+n.name+'.'+k),lo=xt.readInt16BE(s.start);
    assert(s.kind==='p'&&lo!==0&&s.end-s.start===(lo>0?2:4));
    const v=lo>0?lo-1:xt.readInt16BE(s.start+2)*32767-lo-1;
    assert.equal(v,n.values[k]);return v;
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
    assert(n.type===18&&P?.type===29&&p(P,'owner')===n.index);
    const x=raw(P,'pvec'),w=dot(U,subtract(x,O));
    assert(!endpointDot.has(v)||endpointDot.get(v)===w);endpointDot.set(v,w);
    return {v,P:P.index,x,planeSide:sign(w),planeDistanceSquaredBin:bin(w*w,norm(U)*one*one)};
  }
  const loops=[],visited=new Set();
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
      const entry={fin:j,peer:peer.index,edge:e.index,curve:c.index,kind:c.name,curveOwner:p(c,'owner'),
        finSense:f.values.sense,curveSense:c.values.sense};
      let winding=null;
      if(c.type===31){
        const C=raw(c,'centre'),n=raw(c,'normal'),x=raw(c,'x_axis'),[r]=raw(c,'radius',1);
        const side=dot(U,subtract(C,O)),parallel=zero(cross(n,U)),frame=!zero(n)&&!zero(x)&&dot(n,x)===0n&&r>0n;
        assert(!centreDot.has(c.index)||centreDot.get(c.index)===side);centreDot.set(c.index,side);
        entry.carrier={normalParallel:parallel,centrePlaneSide:sign(side),frame};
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
        const {x,...out}=q;add(c.name+':pointPlane:'+q.planeSide);
        if(c.type===31)add(c.name+':pointCircle:'+((q.circlePlaneSide||q.circleRadialSide)?'miss':'exact'));
        if(c.type===30)add(c.name+':pointLine:'+(q.lineExact?'exact':'miss'));
        return out;
      });
      if(winding!==null)entry.verifiedFullRingWinding=winding;
      uses.push(entry);
      j=fw.index;if(j===j0)break;
    }
    assert.equal(seen.size,g.nodes.filter(n=>n.type===17&&n.values.loop===i).length);
    assert(uses.every((u,j)=>u.points[1]?.v===uses[(j+1)%uses.length].points[0]?.v));
    loops.push({loop:i,uses});i=p(L,'next');
  }
  assert.equal(visited.size,g.nodes.filter(n=>n.type===15&&n.values.face===F.index).length);
  const outer=loops.find(l=>l.uses.some(u=>u.edge===2149));assert(outer?.uses.length===1);
  const known=outer.uses[0];assert(known.carrier.normalParallel&&known.carrier.centrePlaneSide===0&&known.verifiedFullRingWinding);
  const e0=[...endpointDot.values()][0];
  assert(endpointDot.size===60&&e0<0n&&new Set(endpointDot.values()).size===1);
  assert(centreDot.size===47&&[...centreDot.values()].filter(x=>x===e0).length===45);
  assert([...centreDot.values()].filter(x=>x===0n).length===2);
  const k=bin(e0*e0,norm(U)*one*one);
  const lowerExact=(e0*e0<<BigInt(-k))===norm(U)*one*one;
  return {face:F.index,surface:surface.index,faceSense:F.values.sense,planeSense:surface.values.sense,knownBandLoop:outer.loop,
          exactOffset:{uniqueEndpoints:endpointDot.size,allSameSignedDot:true,squaredDistanceBinExponent:k,equalsBinLower:lowerExact,
          distinctCircleCentresAtEndpointLevel:45,distinctCoplanarCircleCentres:2},count,loops};
}
