function wedgeUses(x,g,N,body){
 const spans=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 const u=1n<<1074n,U=u*u;
 function raw(n,k){
   const s=spans.get(n.index+':'+n.name+'.'+k),vs=[n.values[k]].flat();
   assert.equal(s.end-s.start,8*vs.length);
   return vs.map((v,i)=>{
     assert(Number.isFinite(v)&&Object.is(v,x.readDoubleBE(s.start+8*i)));
     assert(x.readBigUInt64BE(s.start+8*i)!==0xc2bc928f996e0000n);
     return exact(v);
   });
 }
 function ptr(n,k){
   const s=spans.get(n.index+':'+n.name+'.'+k);assert(s?.kind==='p');
   const a=x.readInt16BE(s.start),q=a>0?a-1:x.readInt16BE(s.start+2)*32767-a-1;
   assert(a&&s.end-s.start===(a>0?2:4)&&q===n.values[k]);return q;
 }
 function bin(n,d){
   assert(n>0n&&d>0n);
   let k=n.toString(2).length-d.toString(2).length;
   if(k>=0?n<d<<BigInt(k):n<<BigInt(-k)<d)k--;
   return [k,k>=0?n===d<<BigInt(k):n<<BigInt(-k)===d];
 }
 const misses={},counts={};
 function test(k,n,d,ids){
    const label=k+(n?':miss':':exact');counts[label]=(counts[label]??0)+1;
    if(n)(misses[k]??=[]).push([...ids,...bin(n<0n?-n:n,d),sign(n)]);
 }
 const nativeEdges=g.nodes.filter(n=>n.type===16&&ptr(n,'owner')===body.ptr);
 for(const e of nativeEdges){
    const a=N.get(ptr(e,'fin')),b=N.get(ptr(a,'other')),cv=N.get(ptr(e,'curve'));
    assert(a.type===17&&b.type===17&&ptr(b,'other')===a.index&&ptr(a,'edge')===e.index&&ptr(b,'edge')===e.index);
    assert(!ptr(a,'curve')&&!ptr(b,'curve')&&ptr(cv,'owner')===e.index);
    const sites=[a,b].map(f=>{
      const v=N.get(ptr(f,'vertex')),p=N.get(ptr(v,'point'));
      assert(v.type===18&&ptr(v,'owner')===body.ptr&&p.type===29&&ptr(p,'owner')===v.index);
      return {p,v,d:raw(p,'pvec')};
    });
    assert(sites[0].v.index!==sites[1].v.index);
    for(const [i,site] of sites.entries()){
       const {d,p,v}=site,ids=[e.index,[a,b][i].index,v.index,p.index,cv.index];
       if(cv.name==='LINE'){
          const dir=raw(cv,'direction'),c=cross(subtract(d,raw(cv,'pvec')),dir);
          test('LINE distance squared',dot(c,c),dot(dir,dir)*U,ids);
       }else{
          assert(cv.name==='CIRCLE');
          const w=subtract(d,raw(cv,'centre')),n=raw(cv,'normal'),r=raw(cv,'radius')[0];
          const side=dot(w,n),c=cross(w,n),nn=dot(n,n);
          assert(nn&&r>0n);
          test('CIRCLE plane distance squared',side*side,nn*U,ids);
          test('CIRCLE squared radial residual',dot(c,c)-r*r*nn,nn*U,ids);
       }
    }
    for(const f of [a,b]){
       const l=N.get(ptr(f,'loop')),F=N.get(ptr(l,'face')),s=N.get(ptr(F,'surface'));
       assert(l.type===15&&F.type===14);
       for(const {d,p,v} of sites){
          const ids=[e.index,f.index,v.index,p.index,s.index,F.index],w=subtract(d,raw(s,'pvec'));
          if(s.name==='PLANE'){
             const n=raw(s,'normal'),side=dot(w,n);
             test('PLANE distance squared',side*side,dot(n,n)*U,ids);
          }else{
             assert(s.name==='CYLINDER');
             const n=raw(s,'axis'),r=raw(s,'radius')[0],c=cross(w,n),nn=dot(n,n);
             assert(nn&&r>0n);
             test('CYLINDER squared radial residual',dot(c,c)-r*r*nn,nn*U,ids);
          }
       }
    }
 }
 assert.equal(Object.values(counts).reduce((a,b)=>a+b,0),58);
 return {counts,misses};
}

function cellWords(x,g,N,body){
 const spans=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 function get(n,k){
   const s=spans.get(n.index+':'+n.name+'.'+k), vals=[n.values[k]].flat();
   assert.equal(s.end-s.start,8*vals.length);
   return vals.map((v,i)=>{
      const a=s.start+8*i;assert(Number.isFinite(v)&&Object.is(v,x.readDoubleBE(a)));
      return x.subarray(a,a+8).toString('hex');
   });
 }
 const params={LINE:['pvec','direction'],PLANE:['pvec','normal'],CIRCLE:['centre','normal','radius'],CYLINDER:['pvec','axis','radius']};
 const rows=new Map();
 function entry(role,e,f,v,p,c){
    if(!params[c.name])throw Error('unexpected literal carrier');
    const key=[p.index,c.index].join(':');
    if(!rows.has(key))rows.set(key,{kind:c.name,p:p.index,carrier:c.index,point:get(p,'pvec'),
      fields:params[c.name].map(k=>get(c,k)),secondary:c.name==='LINE'?null:get(c,'x_axis'),uses:[]});
    rows.get(key).uses.push([role,e.index,f.index,v.index]);
 }
 for(const e of g.nodes.filter(n=>n.type===16&&n.values.owner===body.ptr)){
    const a=N.get(e.values.fin),b=N.get(a.values.other),curve=N.get(e.values.curve);
    assert(a&&b&&a.values.edge===e.index&&b.values.edge===e.index&&b.values.other===a.index);
    assert(!a.values.curve&&!b.values.curve&&curve.values.owner===e.index);
    for(const f of [a,b]){
       const v=N.get(f.values.vertex),p=N.get(v.values.point);
       assert(v.values.owner===body.ptr&&p.values.owner===v.index);
       entry('edge',e,f,v,p,curve);
       for(const side of [a,b]){
          const face=N.get(N.get(side.values.loop).values.face);
          entry('face',e,side,v,p,N.get(face.values.surface));
       }
    }
 }
 return [...rows.values()].sort((a,b)=>a.p-b.p||a.carrier-b.carrier);
}
