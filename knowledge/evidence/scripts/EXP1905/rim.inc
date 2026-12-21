function checkRim(xt,g,N,b){
  const target=N.get(1564),disk=N.get(2119),edge=N.get(2153),a=N.get(2156),peer=N.get(4208);
  assert(b.length===1&&target.type===14&&disk.type===14&&edge.type===16&&a.type===17&&peer.type===17);
  const S=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
  function ptr(n,k){
    const s=S.get(n.index+':'+n.name+'.'+k);
    assert(s?.kind==='p');
    const v=xt.readInt16BE(s.start);
    assert(v!==0&&s.end-s.start===(v>0?2:4));
    const q=v>0?v-1:xt.readInt16BE(s.start+2)*32767-v-1;
    assert.equal(q,n.values[k]);return q;
  }
  function raw(n,k,width=3){
     const s=S.get(n.index+':'+n.name+'.'+k);
     assert(s.end-s.start===8*width);
     return [n.values[k]].flat().map((x,i)=>{
       assert(Number.isFinite(x)&&Object.is(x,xt.readDoubleBE(s.start+8*i)));
       return exact(x);
     });
  }
  assert(!g.header.littleEndian);
  assert(ptr(a,'edge')===edge.index&&ptr(peer,'edge')===edge.index&&ptr(a,'other')===peer.index&&ptr(peer,'other')===a.index);
  assert(ptr(edge,'fin')===a.index&&ptr(N.get(ptr(a,'loop')),'face')===disk.index&&ptr(N.get(ptr(peer,'loop')),'face')===target.index);
  assert(ptr(a,'vertex')===0&&ptr(peer,'vertex')===0);
  const ring=N.get(ptr(edge,'curve')),cy=N.get(ptr(target,'surface'));
  assert(ring.type===31&&cy.type===51&&ptr(ring,'owner')===edge.index);
  const axis=raw(cy,'axis'),origin=raw(cy,'pvec'),normal=raw(ring,'normal'),c=raw(ring,'centre'),u=raw(ring,'x_axis');
  const [R]=raw(cy,'radius',1),[r]=raw(ring,'radius',1);
  const zero=x=>!x.some(Boolean);
  assert(!zero(axis)&&!zero(normal)&&!zero(u)&&dot(u,normal)===0n&&R>0n&&r>0n);
  const commonAxis=zero(cross(axis,normal)),centreOnAxis=zero(cross(subtract(c,origin),axis)),sameRadius=R===r;
  function makeBin(n,d){
    if(!n)return null;
    if(n<0n)n=-n;
    let k=n.toString(2).length-d.toString(2).length;
    if(k>=0?n<d<<BigInt(k):n<<BigInt(-k)<d)k--;
    return k;
  }
  const pow=1n<<1074n;
  const rz=makeBin(r-R,pow);
  const centreVector=cross(subtract(c,origin),axis),cz=makeBin(dot(centreVector,centreVector),dot(axis,axis)*pow*pow);
  const loops=[],seen=new Set();
  for(let i=ptr(target,'loop');i;){
    const l=N.get(i);
    assert(l?.type===15&&ptr(l,'face')===target.index&&!seen.has(i));seen.add(i);
    const fins=[],fs=new Set(),start=ptr(l,'fin');assert(start);
    for(let j=start,first=true;first||j!==start;){
      first=false;
      const f=N.get(j);assert(f?.type===17&&!fs.has(j)&&ptr(f,'loop')===i);fs.add(j);
      const e=N.get(ptr(f,'edge')),p=N.get(ptr(f,'other')),c0=N.get(ptr(e,'curve')),Q=N.get(ptr(f,'forward'));
      assert(e?.type===16&&p?.type===17&&ptr(p,'other')===j&&ptr(p,'edge')===e.index&&ptr(Q,'backward')===j);
      fins.push([j,e.index,c0?.name??'missing',c0?.index??0,ptr(f,'vertex'),ptr(p,'vertex'),p.index]);
      j=Q.index;
    }
    assert.equal(fs.size,g.nodes.filter(n=>n.type===17&&n.values.loop===i).length);
    loops.push([i,fins]);i=ptr(l,'next');
  }
  assert.equal(seen.size,g.nodes.filter(n=>n.type===15&&n.values.face===target.index).length);
  const M=B.build(g),[F,E,V]=maps(g,N);
  const row=M.faces.find(f=>F.get(f.id)?.index===target.index);
  assert(row?.surface.type==='cylinder');
  const band=gateCylinder(row,M,N,F,E,V);
  const constraints=loops.map(([l,uses])=>{
    assert(uses.length===1);
    const [fid,eid,kind,cid,vx,px,op]=uses[0], f=N.get(fid),e=N.get(eid), c0=N.get(cid), o=N.get(op);
    assert(kind==='CIRCLE'&&vx===0&&px===0&&ptr(f,'forward')===fid&&ptr(f,'backward')===fid);
    assert(ptr(f,'curve')===0&&ptr(o,'curve')===0);
    const nr=raw(c0,'normal'),p=raw(c0,'centre'),u=raw(c0,'x_axis'),[rad]=raw(c0,'radius',1);
    assert(!zero(nr)&&!zero(u)&&dot(nr,u)===0n&&rad===R&&zero(cross(nr,axis))&&zero(cross(subtract(p,origin),axis)));
    const nextFace=N.get(ptr(N.get(ptr(o,'loop')),'face')),nextSurface=N.get(ptr(nextFace,'surface'));
    const level=dot(subtract(p,origin),axis);
    let peerPlane=null;
    if(nextSurface?.type===50){
      const np=raw(nextSurface,'normal'),po=raw(nextSurface,'pvec');
      peerPlane={normalParallel:zero(cross(np,nr)),centreOnPlane:dot(np,subtract(p,po))===0n};
    }
    return {loop:l,fin:fid,edge:eid,ring:cid,curveOwner:ptr(c0,'owner'),peerFin:op,
            peerFace:nextFace.index,peerSurface:nextSurface.name,peerPlane,level};
  });
  const [r0,r1]=constraints;
  assert(r0.level!==r1.level&&band.status==='strict exact annular band');
  assert(band.lowerOrdinal===(r0.level<r1.level?0:1));
  const levels={lowerOrdinal:band.lowerOrdinal,oppositeWinding:band.rings[0].winding===-band.rings[1].winding};
  return {neighborFace:target.index,cylinder:cy.index,ring: ring.index,commonAxis,centreOnAxis,sameRadius,
          levels,rawRings:constraints.map(({level,...q})=>q),
          radiusDifferenceSign:sign(r-R),radiusDifferenceBinMetres:rz,axisOffsetSquaredBinMetres:cz,
          loops,band,rowId:row.id};
}
