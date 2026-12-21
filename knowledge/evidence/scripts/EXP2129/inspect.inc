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
    const desc=n=>n?[n.index,n.name]:null;
    const B=surfaces.find(s=>s.name==='BLENDED_EDGE'),Q=surfaces.find(s=>s!==B);
    const nodes=(n,k)=>n.values[k].map(id=>N.get(id));
    const spine=ptr(B,'spine'),starts=['start','end'].map(k=>ptr(B,k));
    const f3=(n,k)=>{const [a,z]=raw(n,k);assert(z-a===24);return [a,a+8,a+16].map(l=>dy(l));};
    function dy(k){
      const w=xt.readBigUInt64BE(k), e=Number(w>>52n&2047n), f=w&((1n<<52n)-1n);
      assert(e<2047);
      return (w>>63n?-1n:1n)*(e?((1n<<52n)+f)<<BigInt(e-1):f);
    }
    const U=1n<<1074n,dot=(a,b)=>a.reduce((acc,k,i)=>acc+k*b[i],0n);
    const bw=raw(B,'range');assert(bw[2].length===32&&bw[2].slice(0,16)===bw[2].slice(16));
    const cut=[ptr(c,'start'),ptr(c,'end')], chart=ptr(c,'chart');
    assert(chart.name==='CHART'&&cut.every(n=>n.name==='LIMIT'&&n.values.type==='L'));
    const [xa,xz]=raw(chart,'hvec');
    assert(xz-xa===24*chart.values.chart_count&&chart.values.chart_count>=2);
    const XYZ=cut.map((n,k)=>{const [a,z]=raw(n,'hvec'),e=k?xz-24:xa;
      assert(z-a===24&&xt.subarray(a,z).equals(xt.subarray(e,e+24)));
      return [a,a+8,a+16].map(dy);
    });
    const ownP=pts.map(p=>f3(N.get(p.point),'pvec'));
    assert(XYZ.every(a=>ownP.filter(p=>p.every((x,i)=>x===a[i])).length===1));
    assert(ptr(B,'owner').name==='FACE'&&ptr(ptr(B,'owner'),'surface')===B);
    assert(spine.name==='INTERSECTION');
    assert(B.values.boundary.every(x=>x===0)&&starts.every(x=>!x));
    const [ba,bz]=raw(B,'boundary');assert(bz-ba===4&&xt.readUInt32BE(ba)===65537);
    for(const k of ['start','end']){const [a,z]=raw(B,k);assert(z-a===2&&xt.readInt16BE(a)===1);}
    const A=f3(Q,Q.name==='PLANE'?'normal':'axis'),O=f3(Q,'pvec'),aa=dot(A,A);assert(aa>0n);
    const r=Q.name==='CYLINDER'?dy(raw(Q,'radius')[0]):null;
    if(r!==null)assert(r>0n);
    const out=XYZ.map(P=>{
      const D=P.map((x,i)=>x-O[i]),d=dot(A,D);
      const v=r===null?d:(dot(D,D)-r*r)*aa-d*d;
      const cross=[D[1]*A[2]-D[2]*A[1],D[2]*A[0]-D[0]*A[2],D[0]*A[1]-D[1]*A[0]];
      if(r!==null)assert(v===dot(cross,cross)-r*r*aa);
      let bin=null;
      if(v&&r!==null){
        const n=v<0n?-v:v,k=aa*U*U;
        let j=n.toString(2).length-k.toString(2).length;
        const ge=i=>i>=0?n>=k<<BigInt(i):n<<BigInt(-i)>=k;
        if(!ge(j))j--;
        assert(ge(j)&&!ge(j+1));bin=[j,j+1];
      }
      return {sign:v>0n?1:v<0n?-1:0,squaredRadialResidualLog2MetresSquared:bin};
    });
    rows.push({curve:i,edge:j,body:b.index,surfaces:surfaces.map(desc),blend:desc(B),
      blendType:B.values.blend_type,blendSense:B.values.sense,
      definingSupports:nodes(B,'surface').map(desc),spine:desc(spine),spineOwner:desc(ptr(spine,'owner')),spineSupports:nodes(spine,'surface').map(desc),
      spineLimits:['start','end'].map(k=>{const a=ptr(spine,k);return [desc(a),a?.values.type??null];}),
      constantRange:B.values.range[0]===B.values.range[1],unitThumb:B.values.thumb_weight.every(v=>v===1),
      nullBlendSlots:[...B.values.boundary,B.values.start,B.values.end],peerAxisExactUnit:aa===U*U,
      owner:desc(ptr(c,'owner')),carrier:desc(cv),pts:pts.map(({xyz,...p})=>p),peerEndpointResidual:out});
 }
 return {rows};
}
