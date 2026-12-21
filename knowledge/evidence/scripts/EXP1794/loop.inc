  if(h.startsWith('3c4752f1')&&b.index===2){
    const F=N.get(646), L=N.get(669), S=N.get(get(F,'surface'));
    assert(get(L,'face')===F.index&&get(F,'loop')===L.index&&[F.values.shell,F.values.front_shell].some(i=>N.get(i)?.values.body===2));
    const start=get(L,'fin'), seen=new Set(), row=[], points=[];
    for(let i=start;!seen.has(i);){
      seen.add(i);
      const f=N.get(i),p=N.get(get(f,'other')),e=N.get(get(f,'edge')),nx=N.get(get(f,'forward'));
      assert(get(f,'loop')===669&&get(p,'other')===i&&get(p,'edge')===e.index&&get(e,'owner')===2&&get(nx,'backward')===i);
      const a=pointFrom(p,b),z=pointFrom(f,b);assert(a&&z);
      points.push([get(p,'vertex'),get(f,'vertex')]);
      const fcurve=get(f,'curve'), ec=get(e,'curve'), t=N.get(fcurve||ec);
      const bs=t?.name==='TRIMMED_CURVE'?N.get(get(t,'basis_curve')):t;
      row.push({fin:i,peer:p.index,next:nx.index,edge:e.index,tail:get(p,'vertex'),head:get(f,'vertex'),primary:ec,alternative:fcurve,carrier:t?.name??null,basis:bs?.name??null,ownSurface:bs?.name==='SP_CURVE'?get(bs,'surface')===S.index:null,
        trimMatches:t?.name==='TRIMMED_CURVE'?[compareVector(a.f,field(t,'point_1',3)),compareVector(z.f,field(t,'point_2',3))]:null});
      i=nx.index;if(seen.has(i))assert(i===start);
    }
    assert(row.length===4);
    console.error(JSON.stringify({face:646,loop:669,support:[S.index,S.name],finCycle:row,vertexJoins:points.map((p,i)=>p[1]===points[(i+1)%points.length][0])}));
  }
