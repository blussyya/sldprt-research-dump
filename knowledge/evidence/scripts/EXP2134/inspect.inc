const plan=new Map(JSON.parse(fs.readFileSync(process.env.PICK)).map(z=>[key(z[0],z[1],z[2]),z]));
function inspect(xt,g,t,p){
 const q=plan.get(key(p.h,p.stream,p.frame));assert(q&&p.expandedDigest===q[3]);
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.filter(z=>z.node!==undefined).map(z=>[z.node+':'+z.label,z]));
 const slot=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
 const raw=(n,k)=>{const a=slot(n,k);assert(a&&a.start>=n.start&&a.end<=n.end);
     return [a.start,a.end,xt.subarray(a.start,a.end).toString('hex')];};
 const ptr=(n,k)=>{const a=slot(n,k);assert(a?.kind==='p'&&a.value===n.values[k]);const w=xt.readInt16BE(a.start);
     const v=w>0?w-1:xt.readInt16BE(a.start+2)*32767-w-1;assert(w!==0&&v===a.value);return N.get(v);};
 const rows=[];
 for(const [i,j,ids,order] of q[4]){
    const c=N.get(i),e=N.get(j);assert(c?.name==='INTERSECTION'&&e?.name==='EDGE');
    const cv=ptr(e,'curve');assert(cv===c||cv?.name==='TRIMMED_CURVE'&&ptr(cv,'basis_curve')===c);
    assert.deepEqual(c.values.surface,ids);
    const surfaces=ids.map(id=>N.get(id));assert.deepEqual(surfaces.map(x=>x.name),order);
    const b=ptr(e,'owner'),f=ptr(e,'fin'),x=ptr(f,'other');
    assert(b?.name==='BODY'&&f?.name==='FIN'&&x?.name==='FIN'&&f!==x&&ptr(f,'edge')===e&&ptr(x,'edge')===e&&ptr(x,'other')===f);
    const pts=[f,x].map(n=>{
      const V=ptr(n,'vertex'),P=V?ptr(V,'point'):null,l=ptr(n,'loop'),F=ptr(l,'face'),s=ptr(F,'surface');
      assert(l?.name==='LOOP'&&F?.name==='FACE'&&surfaces.includes(s));
      const shell=ptr(F,'shell'),R=ptr(shell,'region');assert(R?.name==='REGION'&&ptr(R,'body')===b);
      if(!V||!P)return {fin:n.index,face:F.index,surface:s.index,point:null};
      assert(V.name==='VERTEX'&&P.name==='POINT'&&ptr(V,'owner')===b&&ptr(P,'owner')===V);
      return {fin:n.index,face:F.index,surface:s.index,point:P.index,xyz:raw(P,'pvec')};
    });
    const w=cv;
    assert(w.name==='TRIMMED_CURVE'&&ptr(w,'owner')===e&&ptr(w,'basis_curve')===c);
    assert([w,b].includes(ptr(c,'owner')));
    assert(f.values.sense!==x.values.sense&&[f,x,w,c].every(n=>['+','-'].includes(n.values.sense)));
    assert.deepEqual(pts.map(z=>z.surface).sort((a,b)=>a-b),ids.slice().sort((a,b)=>a-b));
    for(const n of [f,x]){
      const l=ptr(n,'loop'),seen=new Set();let t=ptr(l,'fin'),a=t;
      while(!seen.has(t.index)){
        assert(t.name==='FIN'&&ptr(t,'loop')===l);seen.add(t.index);
        const z=ptr(t,'forward');assert(ptr(z,'backward')===t);t=z;
      }
      assert(a===t&&seen.has(n.index));
    }
    const val=(n,k,width,kind)=>{
      const a=slot(n,k);assert(a?.kind===kind&&a.end-a.start===width&&a.start>=n.start&&a.end<=n.end);
      const r=xt.subarray(a.start,a.end);assert([...Array(width/8)].every((_,i)=>Number.isFinite(r.readDoubleBE(8*i))));return r;
    };
    const pp=['parm_1','parm_2'].map(k=>val(w,k,8,'f'));
    const ends=['point_1','point_2'].map(k=>val(w,k,24,'v'));
    const fin=pts.map(z=>z.xyz?Buffer.from(z.xyz[2],'hex'):null);
    const lim=['start','end'].map(k=>{
      const n=ptr(c,k),a=n&&slot(n,'hvec');
      return n?.name==='LIMIT'&&n.values.type==='L'&&a?.end-a?.start===24?[n.index,val(n,'hvec',24,'h')]:null;
    });
    const H=ptr(c,'chart'), h=slot(H,'hvec');
    assert(H.name==='CHART'&&h.kind==='h'&&h.end-h.start===24*H.values.chart_count&&H.values.chart_count>=2);
    const xyz=[xt.subarray(h.start,h.start+24),xt.subarray(h.end-24,h.end)];
    function cmp(a,b){
      if(!b)return null;
      return a.equals(b)?'bits':[0,8,16].every(i=>a.readDoubleBE(i)===b.readDoubleBE(i))?'signedZeroOnly':'different';
    }
    const sensitivity=ends.map((z,k)=>{const field=slot(w,'point_'+(k+1));return [-4,-2,2,4].map(d=>{
      const a=field.start+d;return fin.some(p=>p?.equals(xt.subarray(a,a+24)));
    });});
    function dy(b,k){
      const w=b.readBigUInt64BE(k),e=Number(w>>52n&2047n),f=w&((1n<<52n)-1n);assert(e<2047);
      return (w>>63n?-1n:1n)*(e?((1n<<52n)+f)<<BigInt(e-1):f);
    }
    const plane=surfaces.find(n=>n.name==='PLANE');
    const planeSigns=plane?[ends,fin].map(pr=>pr.map(b=>{
      if(!b)return null;
      const O=val(plane,'pvec',24,'v'), A=val(plane,'normal',24,'v');
      assert([0,8,16].some(k=>dy(A,k)!==0n));
      const q=[0,8,16].reduce((v,k)=>v+(dy(b,k)-dy(O,k))*dy(A,k),0n);
      return q===0n?0:q<0n?-1:1;
    })):null;
    rows.push({curve:i,edge:j,body:b.index,wrapper:w.index,basisOwner:ptr(c,'owner').index,order,
        fin:pts.map(({xyz,...p})=>p),sense:[w.values.sense,c.values.sense,f.values.sense,x.values.sense],
        aux:[f,x].map(n=>{const a=slot(n,'curve');return a?[a.value,a.end-a.start]:null;}),
        parameterOrder:Math.sign(pp[1].readDoubleBE()-pp[0].readDoubleBE()),
        parameterSpans:['parm_1','parm_2'].map(k=>{const a=slot(w,k);return [a.start,a.end];}),
        limitIDs:lim.map(z=>z?.[0]??null),
        planeSigns,wrapperByFIN:ends.map(a=>fin.map(b=>cmp(a,b))),
        wrapperByL:ends.map(a=>lim.map(b=>cmp(a,b?.[1]))),
        wrapperByChart:ends.map(a=>xyz.map(b=>cmp(a,b))),
        displacedFinBitCopies:sensitivity});
 }
 return {rows};
}
