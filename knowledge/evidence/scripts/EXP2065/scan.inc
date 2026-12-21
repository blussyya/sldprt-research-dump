const SCOPE=JSON.parse(fs.readFileSync(process.env.SCOPE)).cases.filter(x=>x.h.startsWith('0314b484')||x.h.startsWith('5f8e9db3'));
const seen=new Set(),out=[];
for(const [mode,root] of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),cases=SCOPE.filter(x=>x.h===h&&x.mode===mode);
 if(!cases.length||seen.has(h))continue;seen.add(h);
 const q=proof.get(h),M=graph(raw,q),N=new Map(M.sourceParsed.nodes.map(n=>[n.index,n]));
 const record={h,cfg:q.sel.selected,code:q.code,source:[]};
 for(const k of cases){
  const F=N.get(k.face),bs=N.get(F.values.surface);assert(F?.name==='FACE'&&bs?.name==='B_SURFACE'&&bs.index===k.node);
  const q0={face:F.index,B:bs.index,axes:k.axes,loops:[]};
  for(let j=F.values.loop,Lseen=new Set();j;){
   assert(!Lseen.has(j));Lseen.add(j);const l=N.get(j);assert(l.name==='LOOP'&&l.values.face===F.index);
   const first=l.values.fin,fins=[];
   for(let i=first,fseen=new Set();;){
    assert(i&&!fseen.has(i));fseen.add(i);
    const f=N.get(i),p=N.get(f.values.other),e=N.get(f.values.edge);
    assert(f.name==='FIN'&&p.name==='FIN'&&e.name==='EDGE'&&p.values.other===i&&p.values.edge===e.index);
    const primary=N.get(e.values.curve),aux=N.get(f.values.curve),neighbor=N.get(N.get(p.values.loop)?.values.face);
    function cinfo(c){
     if(!c)return null;
     const b=c.name==='TRIMMED_CURVE'?N.get(c.values.basis_curve):c;
     const surf=b?.name==='SP_CURVE'?N.get(b.values.surface):null, curve=b?.name==='SP_CURVE'?N.get(b.values.b_curve):null;
     const chart=b?.name==='INTERSECTION'?N.get(b.values.chart):null,D=b?.name==='INTERSECTION'?N.get(b.values.intersection_data):null;
     return {raw:[c.index,c.name],base:b?[b.index,b.name]:null,actualOwnSurface:surf?.index===bs.index,
        support:surf?.index??null,curve:curve?.index??null,chart:chart?.index??null,data:D?.index??null};
    }
    fins.push({i,edge:e.index,vertex:f.values.vertex,peerVertex:p.values.vertex,
      peerSurface:neighbor?N.get(neighbor.values.surface)?.name:null,
      primary:cinfo(primary),aux:cinfo(aux)});
    const next=f.values.forward;if(next===first)break;assert(N.get(next)?.values.backward===i);i=next;
   }
   q0.loops.push({loop:j,fins});j=l.values.next;
  }
  record.source.push(q0);
 }
 out.push(record);
}
assert.equal(out.length,2);console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
