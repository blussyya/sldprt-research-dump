const surfaceCells=JSON.parse(fs.readFileSync(process.env.CELLS));
const target='c292e7e289e8c8b2f886c79c1e71da02ec1b996ea380d9ed94e8e57173fd052f';
const wanted=new Map();
for(const r of surfaceCells){
 if(!wanted.has(r.face))wanted.set(r.face,[]);
 wanted.get(r.face).push(r);
}
let out=null;
for(const f of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ORI,f)),h=hash(raw);if(h!==target)continue;
 const q=proof.get(h),M=graph(raw,q),g=M.sourceParsed,N=new Map(g.nodes.map(n=>[n.index,n]));
 const result=[];
 for(const [id,cc]of wanted){
  const f=N.get(id),s=N.get(f.values.surface);
  assert(f?.name==='FACE'&&s?.name==='B_SURFACE'&&s.values.owner===id);
  const out=[];
  for(let p=f.values.loop,Lseen=new Set();p;){
   assert(!Lseen.has(p));Lseen.add(p);
   const loop=N.get(p);assert(loop?.name==='LOOP'&&loop.values.face===id);
   const h=loop.values.fin,seen=new Set();
   for(let k=h;k;){
    assert(!seen.has(k));seen.add(k);
    const a=N.get(k),e=N.get(a.values.edge),other=N.get(a.values.other),rec=a.values;
    const curve=N.get(e?.values.curve), local=N.get(rec.curve), peerLoop=N.get(other?.values.loop), peerFace=N.get(peerLoop?.values.face);
    const peer=N.get(peerFace?.values.surface),r={loop:p,fin:k,edge:e?.index??null,other:other?.index??null,peer:peer?.name??null,peerID:peer?.index??null,
      edgeType:curve?.name??null,edgeCurve:curve?.index??null,finCurve:local?.index??null,finType:local?.name??null};
    const params=(c)=>{
     const x=c?.name==='TRIMMED_CURVE'?N.get(c.values.basis_curve):c;
     if(x?.name==='SP_CURVE')return [x.index,x.values.surface,x.values.b_curve];
     return null;
    };
    if(local)r.finBasis=params(local);
    if(curve)r.edgeBasis=params(curve);
    if(curve?.name==='INTERSECTION'){
     const C=N.get(curve.values.chart),D=N.get(curve.values.intersection_data);
     r.chart=C?.index??null;r.data=D?.index??null;r.supports=curve.values.surface;
    }
    out.push(r);
    if(rec.forward===h)break;k=rec.forward;
   }
   p=loop.values.next;
  }
  result.push({face:id,surface:s.index,oldCells:cc.map(x=>x.cells),fins:out});
 }
 out=result;break;
}
assert(out&&out.length===15);
console.log(JSON.stringify(out));
