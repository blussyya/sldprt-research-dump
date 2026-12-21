function checkedDistances(xt,g,N,body){
 const slots=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 function xyz(q,k){
    const s=slots.get(q.index+':'+q.name+'.'+k);
    assert(s.end-s.start===24);
    return q.values[k].map((x,i)=>{
       assert(Number.isFinite(x)&&Object.is(x,xt.readDoubleBE(s.start+8*i)));return exact(x);
    });
 }
 function bin(n,d){
    assert(n>0n&&d>0n);
    let k=n.toString(2).length-d.toString(2).length;
    if(k>=0?n<d<<BigInt(k):n<<BigInt(-k)<d)k--;
    const equal=k>=0?n===d<<BigInt(k):n<<BigInt(-k)===d;
    return [k,equal];
 }
 const one=1n<<1074n,out=[];
 for(const e of g.nodes.filter(n=>n.type===16&&n.values.owner===body.ptr)){
    const p=N.get(e.values.fin),q=N.get(p.values.other),L=N.get(e.values.curve);
    assert(p.type===17&&q.type===17&&q.values.other===p.index&&p.values.edge===e.index&&q.values.edge===e.index);
    assert(L.type===30&&L.values.owner===e.index);
    for(const f of [p,q]){
       const V=N.get(f.values.vertex),P=N.get(V.values.point),x=xyz(P,'pvec');
       const F=N.get(N.get(f.values.loop).values.face),S=N.get(F.values.surface);
       assert(V.type===18&&V.values.owner===body.ptr&&P.type===29&&P.values.owner===V.index&&S.type===50);
       const d=xyz(L,'direction'),c=cross(subtract(x,xyz(L,'pvec')),d),ls=dot(c,c);
       const n=xyz(S,'normal'),ps=dot(n,subtract(x,xyz(S,'pvec')));
       if(ls)out.push(['LINE',e.index,f.index,V.index,P.index,L.index,F.index,...bin(ls,dot(d,d)*one*one)]);
       if(ps)out.push(['PLANE',e.index,f.index,V.index,P.index,S.index,F.index,...bin(ps*ps,dot(n,n)*one*one),sign(ps)]);
    }
 }
 assert(out.length===4);
 return out;
}
