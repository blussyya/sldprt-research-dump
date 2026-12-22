 const NULL=0xc2bc928f996e0000n;
 const Q=1n<<1074n;
 const reason=k=>{emit(k);return k};
 const typed=(n,k)=>N.get(pointer(n,k)?.value);
 function real(at){
   const w=xt.readBigUInt64BE(at),e=Number((w>>52n)&2047n),m=w&((1n<<52n)-1n);
   if(w===NULL||e===2047)return null;
   return (w>>63n?-1n:1n)*(e?((1n<<52n)+m)<<BigInt(e-1):m);
 }
 function field(n,k,kind){
   const s=S.get(n.index+':'+n.name+'.'+k);
   if(!s)return null;
   assert(s.kind===kind&&s.start>=n.start&&s.end<=n.end&&(s.end-s.start)%8===0);
   return Array.from({length:(s.end-s.start)/8},(_,j)=>real(s.start+8*j));
 }
 function xyz(n,k,kind){
   const r=field(n,k,kind);
   return r?.length===3&&r.every(a=>a!==null)?r:null;
 }
 const same=(a,b)=>a&&b&&a.length===b.length&&a.every((v,i)=>v!==null&&v===b[i]);
 const sub=(a,b)=>a.map((z,j)=>z-b[j]);
 const dot=(a,b)=>a.reduce((t,z,i)=>t+z*b[i],0n);
 function bin2(a,b){
    let k=a.toString(2).length-b.toString(2).length;
    const test=j=>j>=0?a>=b<<BigInt(j):a<<BigInt(-j)>=b;
    if(!test(k))k--;
    assert(test(k)&&!test(k+1));return k;
 }
 function plane(q,P){
    const O=xyz(q,'pvec','v'),N0=xyz(q,'normal','v');
    if(!O||!N0||!dot(N0,N0))return {plane:q.index,state:'invalidPlaneFrame'};
    const d=dot(sub(P,O),N0);
    return {plane:q.index,state:d?'strictlyOff':'literalExact',
      sign:d?d>0n?1:-1:0,squaredDistanceMetreSquaredBin:d?bin2(d*d,dot(N0,N0)*Q*Q):null};
 }
 function supports(c){
    const r=S.get(c.index+':INTERSECTION.surface');
    if(!r||r.kind!=='p'||r.start<c.start||r.end>c.end)return null;
    const a=[];let at=r.start;
    for(const t of c.values.surface){
        const w=xt.readInt16BE(at);at+=2;
        let v=w-1;if(w<0){v=xt.readInt16BE(at)*32767-w-1;at+=2;}
        assert(v===t&&v>0);a.push(N.get(v));
    }
    assert(at===r.end&&a.length===2);
    return a.every(Boolean)?a:null;
 }
 function atFin(e,f,B){
    if(f?.name!=='FIN'||typed(f,'edge')!==e)return null;
    const l=typed(f,'loop'),F=typed(l,'face'),surf=typed(F,'surface');
    const sh=typed(F,'shell'),reg=typed(sh,'region');
    if(l?.name!=='LOOP'||F?.name!=='FACE'||!surf||sh?.name!=='SHELL'||reg?.name!=='REGION'||
       typed(reg,'body')!==B||typed(typed(f,'forward'),'backward')!==f||typed(typed(f,'backward'),'forward')!==f)return null;
    const root=typed(l,'fin'),walk=new Set();
    let j=root;
    while(j&&!walk.has(j)){
       if(j.name!=='FIN'||typed(j,'loop')!==l||typed(typed(j,'forward'),'backward')!==j)return null;
       walk.add(j);j=typed(j,'forward');
    }
    if(j!==root||!walk.has(f))return null;
    const V=typed(f,'vertex'),P=typed(V,'point');
    const point=V?.name==='VERTEX'&&typed(V,'owner')===B&&P?.name==='POINT'&&typed(P,'owner')===V?xyz(P,'pvec','v'):null;
    const tr=typed(f,'curve'),finTrim=tr?.name==='TRIMMED_CURVE'&&typed(tr,'owner')===f?tr:null;
    return {f,F,surf,P,point,finTrim};
 }
 for(const e of g.nodes){
    if(e.name!=='EDGE')continue;
    const t=typed(e,'curve'),c=typed(t,'basis_curve');
    if(t?.name!=='TRIMMED_CURVE'||c?.name!=='INTERSECTION')continue;
    emit('EDGE primary trim over INTERSECTION');
    const row={edge:e.index,trim:t.index,basis:c.index};
    rows.push(row);
    const die=k=>{row.status=reason(k);};
    const B=typed(e,'owner'),f=typed(e,'fin'),o=typed(f,'other');
    if(typed(t,'owner')!==e||B?.name!=='BODY'||!(f&&o&&f!==o&&typed(o,'other')===f&&
       typeof f.values.sense==='string'&&[f.values.sense,o.values.sense].sort().join('')==='+-'&&['+','-'].includes(t.values.sense))){
       die('EDGE ownership or FIN pair refused');continue;
    }
    const q=[f,o].map(x=>atFin(e,x,B));if(q.some(x=>!x)){die('FIN body or loop backlink refused');continue;}
    const cOwner=typed(c,'owner');
    if(cOwner!==t&&cOwner!==B){die('basis owner refused');continue;}
    const H=typed(c,'chart'),L0=typed(c,'start'),L1=typed(c,'end'),deps=supports(c);
    row.finIds=q.map(a=>a.f.index);row.faceIds=q.map(a=>a.F.index);
    if(H?.name!=='CHART'||L0?.name!=='LIMIT'||!deps){die('chart, start limit or basis surfaces missing');continue;}
    const p=field(t,'parm_1','f'),pc=field(H,'base_parameter','f'),r=field(t,'parm_2','f');
    const s=xyz(t,'point_1','v');
    if(!p||!pc||!r||!s||r[0]===null||r[0]===p[0]){die('finite nonempty trim parameters refused');continue;}
    if(!same(p,pc)){die('first trim parameter differs from chart base');continue;}
    emit('first trim parameter equals chart base');
    const hc=field(H,'hvec','h'),lc=field(L0,'hvec','h');
    row.chart=H.index;row.start=L0.index;row.end=L1?.index??null;row.startKind=L0.values.type;
    if(!hc||!lc||!Number.isInteger(H.values.chart_count)||hc.length!==3*H.values.chart_count||hc.length<3){
        die('compact chart or limit layout refused');continue;
    }
    row.chartCount=H.values.chart_count;
    if(!same(s,hc.slice(0,3))){die('first trim XYZ differs from chart row zero');continue;}
    if(L0.values.type!=='L'||!same(s,lc)){die('first trim XYZ lacks typed L start copy');continue;}
    emit('trim, chart and L start copy');
    const finEnds=q.filter(a=>same(a.point,s)).map(a=>[a.f.index,a.P.index]);
    const finTrims=q.filter(a=>a.finTrim).flatMap(a=>['point_1','point_2'].filter(k=>same(xyz(a.finTrim,k,'v'),s)).map(k=>[a.f.index,a.finTrim.index,k]));
    if(!finEnds.length&&!finTrims.length){die('no owned FIN point or trim XYZ copy');continue;}
    row.actualFinPointMatches=finEnds;row.reciprocalOwnedTrimXYZMatches=finTrims;
    row.basisSurfaces=deps.map(z=>[z.index,z.name]);
    row.actualSurfaces=q.map(z=>[z.surf.index,z.surf.name]);
    row.planeTests=deps.filter(z=>z.name==='PLANE').map(z=>plane(z,s));
    row.actualPlaneTests=q.filter(z=>z.surf.name==='PLANE').map(z=>plane(z.surf,s));
    row.status=reason(row.planeTests.length?'chart-bound start with literal basis plane':'chart-bound start without basis plane');
 }
 return {counts,rows};
}
const out=[];
const wanted=new Map(JSON.parse(fs.readFileSync(CHECK)).rows.map(q=>[q.h,q]));
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(k=>k==='.git'||k==='not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=wanted.get(h);
 if(!q)continue;wanted.delete(h);
 const cfg=q.sel?.selected;
 if(cfg===null||cfg===undefined)continue;
 const A=L.archive(raw);
 assert.equal(+A.code,+q.code);
 const names=A.names.filter(n=>{
  const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
  return m&&Number(m[1]??0)===cfg;
 });
 const result={h,group:q.group,code:+q.code,config:cfg};
 out.push(result);
 if(names.length!==1){result.status=names.length?'multipleOrdinaryPrimary':'noOrdinaryPrimary';continue;}
 const stream=A.read(names[0]),s=P.sections(stream,0,codec);
 if(s.error||!s.out?.length||s.out[0].kind!=='partition'){result.status='unsupportedOrdinaryFrame';continue;}
 const bytes=Buffer.from(s.out[0].body),g=X.parse(bytes,true);
 if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian){
    result.status='unsupportedNativeTransmit';continue;
 }
 result.status='complete';
 result.digest=sha(bytes);result.streamDigest=sha(stream);
 Object.assign(result,inspect(bytes,g));
}
assert.equal(wanted.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
