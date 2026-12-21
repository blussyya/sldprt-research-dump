const plan=new Map(JSON.parse(fs.readFileSync(process.env.PICK)).map(z=>[key(z[0],z[1],z[2]),z]));
function inspect(xt,g,t,p){
 const q=plan.get(key(p.h,p.stream,p.frame));assert(q&&p.expandedDigest===q[3]);
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.filter(z=>z.node!==undefined).map(z=>[z.node+':'+z.label,z]));
 const slot=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
 const raw=(n,k)=>{const a=slot(n,k);assert(a&&a.start>=n.start&&a.end<=n.end);
     return [a.start,a.end,xt.subarray(a.start,a.end).toString('hex')];};
 const ptr=(n,k)=>{const a=slot(n,k);assert(a?.kind==='p'&&a.value===n.values[k]);const w=xt.readInt16BE(a.start);
     const v=w>0?w-1:xt.readInt16BE(a.start+2)*32767-w-1;assert(w!==0&&v===a.value);return N.get(v);};
 const rows=[],control=[];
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
    const d=ptr(c,'intersection_data'), ds=slot(d,'values');
    const uv=slot(d,'uv_type');
    assert(d.name==='INTERSECTION_DATA'&&ds.kind==='f'&&ds.start>=d.start&&ds.end<=d.end);
    assert(uv.end-uv.start===1&&xt[uv.start]===d.values.uv_type);
    assert(d.values.uv_type===4);
    const W=32,n=H.values.chart_count;
    assert(ds.end-ds.start===W*n||ds.end-ds.start===W*(n+1));
    const valid=b=>{const x=b.readDoubleBE();return Number.isFinite(x)&&x!==0&&x!==-3.14158e13;};
    const locations=pp.map((P,j)=>{
      if(!valid(P))return null;
      const own=ds.start+(j===0?0:n-1)*W,other=ds.start+(j===0?n-1:0)*W;
      const exact=(r)=>[0,8,16,24].filter(k=>P.equals(xt.subarray(r+k,r+k+8)));
      return {own:exact(own),other:exact(other),
        displaced:[-4,-2,2,4].flatMap(delta=>[0,8,16,24].flatMap(k=>{
          const o=own+k+delta;
          return o>=ds.start&&o+8<=ds.end&&P.equals(xt.subarray(o,o+8))?[[k,delta]]:[];
        })),
        interiorRows:[...Array(n-2)].flatMap((_,i)=>exact(ds.start+(i+1)*W).map(k=>[i+1,k])),
        extra:ds.end-ds.start===W*(n+1)?exact(ds.start+n*W):[]};
    });
    control.push({curve:i,p:pp.map(x=>valid(x)?x:null),first:ds.start,last:ds.start+(n-1)*W});
    const finite=ends.map((z,k)=>({
      chartTerminal:cmp(z,xyz[k]),limit:cmp(z,lim[k]?.[1]),
      fin:cmp(z,fin[1-k])
    }));
    rows.push({curve:i,edge:j,body:b.index,wrapper:w.index,basisOwner:ptr(c,'owner').index,order,
        fin:pts.map(({xyz,...p})=>p),sense:[w.values.sense,c.values.sense,f.values.sense,x.values.sense],
        aux:[f,x].map(n=>{const a=slot(n,'curve');return a?[a.value,a.end-a.start]:null;}),
        parameterOrder:Math.sign(pp[1].readDoubleBE()-pp[0].readDoubleBE()),
        parameterSpans:['parm_1','parm_2'].map(k=>{const a=slot(w,k);return [a.start,a.end];}),
        limitIDs:lim.map(z=>z?.[0]??null),
        locations,finite,n,companion:d.index,companionFieldStart:ds.start,wrapperByFIN:ends.map(a=>fin.map(b=>cmp(a,b))),
        wrapperByL:ends.map(a=>lim.map(b=>cmp(a,b?.[1]))),
        wrapperByChart:ends.map(a=>xyz.map(b=>cmp(a,b))),
        displacedFinBitCopies:sensitivity});
 }
 let wrongOwnerTested=0,wrongOwnerHits=0;
 for(const a of control)for(const b of control){
   if(a.curve===b.curve)continue;
   for(const x of a.p)if(x)for(const w of [b.first,b.last])for(let j=0;j<32;j+=8){
     wrongOwnerTested++;wrongOwnerHits+=Number(x.equals(xt.subarray(w+j,w+j+8)));
   }
 }
 return {rows,wrongOwnerTested,wrongOwnerHits};
}
