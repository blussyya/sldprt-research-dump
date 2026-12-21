function planeCells(xt,g,N){
  const F=N.get(1112),P=N.get(F.values.surface),C=N.get(1519),L=N.get(1108);
  assert(F.type===14&&P.index===1155&&P.type===50&&C.type===31&&L.type===15&&L.values.face===F.index);
  const S=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
  function raw(n,k){
    const s=S.get(n.index+':'+n.name+'.'+k),a=n.values[k];
    assert(s.end-s.start===24&&a.length===3&&!g.header.littleEndian);
    return a.map((x,i)=>{
      const p=s.start+8*i;
      assert(Number.isFinite(x)&&Object.is(x,xt.readDoubleBE(p)));
      return xt.subarray(p,p+8).toString('hex');
    });
  }
  const points=g.nodes.filter(n=>n.type===17&&n.values.loop===L.index).map(f=>{
     const v=N.get(f.values.vertex),p=N.get(v.values.point);
     assert(v.type===18&&p.type===29&&p.values.owner===v.index);
     return [p.index,raw(p,'pvec')];
  });
  assert(points.length===60&&new Set(points.map(r=>r[0])).size===60);
  const planes=g.nodes.filter(n=>n.type===50).map(n=>[n.index,raw(n,'normal'),raw(n,'pvec'),
      g.nodes.filter(f=>f.type===14&&f.values.surface===n.index).map(f=>f.index)]);
  return {normal:raw(P,'normal'),origin:raw(P,'pvec'),ringNormal:raw(C,'normal'),ringCentre:raw(C,'centre'),
         ringAxis:raw(C,'x_axis'),points,planes};
}
