 const pin=pinned.get(h);
 assert(pin&&pin.group===group&&pin.cfg===cfg&&pin.code===q.code&&sha(bytes)===pin.expandedDigest&&d.indexOf(e)===pin.stream);
 const get=(r,k)=>N.get(ptr(r,k));
 const hex=s=>bytes.subarray(s.start,s.end).toString('hex');
 function field(n,k){
    const s=n?suffix(n,k):null, v=ptr(n,k);
    return {offset:s?[s.start,s.end]:null,value:v,bits:s?hex(s):null};
 }
 function integers(n,k,w){
    const s=suffix(n,k);if(!s)return null;
    const v=[n.values[k]].flat();assert(s.start>=n.start&&s.end<=n.end&&s.end-s.start===w*v.length);
    const a=g.header.littleEndian?'LE':'BE';
    return v.map((p,i)=>{
       const o=s.start+w*i;
       const q=w===1?bytes[o]:w===2?bytes['readInt16'+a](o):bytes['readInt32'+a](o);
       assert(typeof p==='boolean'?q===(p?1:0):q===p);
       return q;
    });
 }
 function floats(n,k){
    const s=suffix(n,k);if(!s)return null;
    const v=[n.values[k]].flat();assert(s.start>=n.start&&s.end<=n.end&&8*v.length===s.end-s.start);
    return {v:v.map((p,i)=>{
       const a=s.start+8*i,b=Buffer.from(bytes.subarray(a,a+8));if(g.header.littleEndian)b.reverse();
       const q=b.readDoubleBE(0);
       assert(b.toString('hex')==='c2bc928f996e0000'?p===null:Object.is(p,q));
       return p;
    }),s};
 }
 const nullWord='c2bc928f996e0000';
 const located=(s,i)=>{const raw=Buffer.from(bytes.subarray(s.start+8*i,s.start+8*i+8));if(g.header.littleEndian)raw.reverse();return raw.toString('hex');};
 function finite(n){return typeof n==='number'&&Number.isFinite(n);}
 function inspect(e,f,other){
   const L=get(f,'loop'),F=get(L,'face'),T=get(f,'curve'),sp=get(T,'basis_curve'),H=get(F,'surface'),B=get(sp,'b_curve'),U=get(B,'nurbs');
   const row={fin:f.index,other:other.index,face:F?.index??null,host:H?.index??null,hostType:H?.name??null,
              trim:T?.index??null,sp:sp?.index??null,bCurve:B?.index??null,nurbs:U?.index??null};
   const add=(state,details={})=>({...row,...details,state});
   if(L?.name!=='LOOP'||F?.name!=='FACE'||T?.name!=='TRIMMED_CURVE'||ptr(T,'owner')!==f.index||
      sp?.name!=='SP_CURVE'||B?.name!=='B_CURVE'||U?.name!=='NURBS_CURVE')
      return add('typed attachment withheld');
   const R=get(U,'bspline_vertices'),K=get(U,'knots'),M=get(U,'knot_mult');
   row.pointers={finTrim:field(f,'curve'),trimOwner:field(T,'owner'),trimBasis:field(T,'basis_curve'),
                 basisHost:field(sp,'surface'),basisUV:field(sp,'b_curve'),uvOwner:field(B,'owner'),uvNurbs:field(B,'nurbs'),
                 controls:field(U,'bspline_vertices'),knots:field(U,'knots'),multiplicity:field(U,'knot_mult')};
   row.actualHostIdentity=ptr(sp,'surface')===ptr(F,'surface');
   if(R?.name!=='BSPLINE_VERTICES'||K?.type!==128||M?.type!==127){
      if(R?.type!==45||K?.type!==128||M?.type!==127)return add('typed array attachment withheld');
   }
   const p=integers(U,'degree',2)?.[0],d=integers(U,'vertex_dim',2)?.[0],n=integers(U,'n_vertices',4)?.[0],q=integers(U,'n_knots',4)?.[0];
   const periodic=integers(U,'periodic',1)?.[0],rational=integers(U,'rational',1)?.[0];
   const C=floats(R,'vertices'),t=floats(K,'knots'),m=integers(M,'mult',2);
   const ends=['parm_1','parm_2'].map(k=>floats(T,k));
   row.degree=p;row.dimension=d;row.controls=n;row.declaredKnots=q;row.periodic=periodic;row.rational=rational;
   row.parameters=ends.map(x=>x?{word:located(x.s,0),offset:x.s.start}:null);
   if(!C||!t||!m||ends.some(x=>!x||x.v.length!==1))return add('required scalar or array span absent');
   row.physicalCounts=[C.v.length,t.v.length,m.length];
   const rflags=[periodic,rational].every(x=>x===0||x===1);
   if(!rflags||!Number.isInteger(p)||p<1||n<=p||d!==(rational?3:2)||C.v.length!==d*n||q<2||
           q>t.v.length||t.v.length!==m.length)return add('declared dimension/count withheld');
   if(C.v.some(x=>!finite(x)))return add('nonfinite or null homogeneous control');
   row.positiveWeights=rational?C.v.filter((_,i)=>i%d===d-1).every(x=>x>0):null;
   if(rational&&!row.positiveWeights)return add('nonpositive rational weight');
   if(t.v.slice(0,q).some(x=>!finite(x))||!t.v.slice(1,q).every((x,i)=>t.v[i]<x)||
        m.slice(0,q).some(x=>x<=0||x>p+1))return add('invalid counted knot prefix');
   row.tailSlots=t.v.length-q;
   if(t.v.slice(q).some(x=>x!==null&&x!==0)||m.slice(q).some(x=>x!==0))
      return add('physical tail not recognized as null/zero plus zero multiplicity');
   row.tailKinds={literalNull:t.v.slice(q).filter(x=>x===null).length,numericZero:t.v.slice(q).filter(x=>x===0).length};
   const expanded=[];
   for(let i=0;i<q;i++)for(let j=0;j<m[i];j++)expanded.push(i);
   row.expandedKnotCount=expanded.length;
   if(expanded.length!==n+p+1)return add('canonical multiplicity total withheld');
   const low=expanded[p],high=expanded[n],a=t.v[low],b=t.v[high];
   row.domain={low:located(t.s,low),high:located(t.s,high),clampedStart:m[0]===p+1,clampedEnd:m[q-1]===p+1};
   if(!(a<b))return add('empty canonical domain');
   const v=ends.map(x=>x.v[0]);
   if(v.some(x=>!finite(x)))return add('nonfinite or null trim parameter');
   row.position=v.map(x=>x<a?'below':x===a?'low':x>b?'above':x===b?'high':'interior');
   row.trimOrder=v[0]===v[1]?'equal':v[0]<v[1]?'increasing':'decreasing';
   if(row.position.some(x=>x==='below'||x==='above'))return add(periodic?'outside literal periodic canonical interval, no wrap applied':'outside literal canonical interval');
   if(v[0]===v[1])return add('zero saved parameter span, no turn inferred');
   if(periodic||H?.name==='B_SURFACE'){
     const pack=(n,k)=>{const s=floats(n,k);return s.v.map((_,i)=>located(s.s,i));};
     if(periodic)assert(row.actualHostIdentity&&['PLANE','CYLINDER'].includes(H.name));
     row.checkInput={controls:pack(R,'vertices'),knots:pack(K,'knots').slice(0,q),multiplicity:m.slice(0,q),
                     chart:periodic?[H.name==='PLANE'?'normal':'axis','x_axis',...(H.name==='CYLINDER'?['radius']:[])].map(k=>pack(H,k)):null};
   }
   if(!periodic&&H?.name==='B_SURFACE'){
     const pack=(n,k)=>{const q=floats(n,k);return q?{words:q.v.map((_,i)=>located(q.s,i)),offset:q.s.start}:null;};
     const n=get(H,'nurbs'),d=get(H,'data'),g=get(n,'bspline_vertices');
     assert(n?.type===126&&d?.type===125&&g?.type===45);
     row.surfaceInput={id:n.index,data:d.index,controls:g.index,grid:pack(g,'vertices'),dim:integers(n,'vertex_dim',2)[0],
       rational:integers(n,'rational',1)[0],form:integers(n,'surface_form',1)[0],
       special:['analytic_form','swept_form','spun_form','blend_form'].map(k=>ptr(d,k)),
       trim:['point_1','point_2'].map(k=>pack(T,k)),
       vertices:[f,other].map(k=>ptr(k,'vertex')),axes:[]};
     const PL=get(other,'loop'),PF=get(PL,'face'),PH=get(PF,'surface'),PT=get(other,'curve'),PS=get(PT,'basis_curve');
     const EB=get(e,'owner');
     row.surfaceInput.edgeWord=pack(e,'tolerance');
     assert(row.surfaceInput.edgeWord?.words.length===1);
     const sameBody=face=>['shell','front_shell'].some(k=>{
       const x=get(face,k), y=get(x,'region');
       return x?.name==='SHELL'&&(get(x,'body')===EB||(y?.name==='REGION'&&get(y,'body')===EB));
     });
     assert(PL?.name==='LOOP'&&PF?.name==='FACE'&&sameBody(PF)&&sameBody(F));
     assert(PT?.name==='TRIMMED_CURVE'&&get(PT,'owner')===other&&PS?.name==='SP_CURVE');
     assert(get(PS,'surface')===PH);
     if(PH.name==='PLANE'||PH.name==='CYLINDER'){
       row.surfaceInput.peer={fin:other.index,face:PF.index,host:PH.index,type:PH.name,
            chart:(PH.name==='PLANE'?['pvec','normal']:['pvec','axis','radius']).map(k=>pack(PH,k))};
     }
     for(const k of ['u','v']){
        const h=get(n,k+'_knots'),m=get(n,k+'_knot_mult');
        assert(h?.type===128&&m?.type===127);
        row.surfaceInput.axes.push({periodic:integers(n,k+'_periodic',1)[0],closed:integers(n,k+'_closed',1)[0],
          degree:integers(n,k+'_degree',2)[0],nVerts:integers(n,'n_'+k+'_vertices',4)[0],
          nKnots:integers(n,'n_'+k+'_knots',4)[0],knots:pack(h,'knots'),mults:integers(m,'mult',2),
          original:pack(d,'original_'+k+'int'),extended:pack(d,'extended_'+k+'int')});
     }
   }
   return add(periodic?'periodic saved endpoints inside canonical interval, no wrap applied':'nonperiodic nonzero literal interval admitted');
 }
 const edgeRows=[];
 for(const E0 of g.nodes.filter(n=>n.name==='EDGE'&&ptr(n,'curve')===0&&({'0739c559':[6321],'4803f393':[20805]}[h.slice(0,8)]||[]).includes(n.index))){
    const f=get(E0,'fin'),o=get(f,'other');
    assert(f?.name==='FIN'&&o?.name==='FIN'&&f!==o&&get(o,'other')===f&&get(f,'edge')===E0&&get(o,'edge')===E0);
    const b=get(E0,'owner');assert(b?.name==='BODY');
    edgeRows.push({edge:E0.index,body:b.index,literalPrimary:field(E0,'curve'),terms:[inspect(E0,f,o),inspect(E0,o,f)]});
 }
 out.push({h,group,cfg,code:q.code,expandedDigest:pin.expandedDigest,stream:pin.stream,edges:edgeRows.filter(e=>e.terms.some(v=>v.hostType==='B_SURFACE'))});
