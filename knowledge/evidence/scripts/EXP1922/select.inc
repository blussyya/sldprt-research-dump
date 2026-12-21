const audit=JSON.parse(fs.readFileSync(S+'/EXP1894/final.json'));
const scope=audit.find(r=>r.h.startsWith('e1f76e46'));
assert(scope.code===3400&&scope.group==='net'&&scope.selection.selected===0&&scope.frames.length===1);
const [source]=scope.frames;
const I=JSON.parse(fs.readFileSync(S+'/EXP1876/inventory.json'));
assert(![...I.solids,...I.sheets].some(r=>r.fileSHA256===scope.h));
const occurrence=fs.readdirSync(FIX,{recursive:true}).filter(f=>/\.sldprt$/i.test(f)&&path.basename(f).toLowerCase().startsWith(scope.h));
assert(occurrence.length===1);
const raw=fs.readFileSync(path.join(FIX,occurrence[0]));
assert(hash(raw)===scope.h);
const A=L.archive(raw),name=source.source,stream=A.read(name);
assert(A.code===scope.code&&/^(?:Contents\/)?(?:Config-0-)?Partition$/i.test(name));
assert(hash(stream)===source.streamDigest);
const p=P.sections(stream,0,codec);
assert(!p.error&&p.out[0].kind==='partition'&&p.out.length===scope.primary.partitions.length);
const xt=Buffer.from(p.out[0].body);
assert(hash(xt)===source.expandedDigest);
const g=X.parse(xt,true),N=new Map(g.nodes.map(n=>[n.index,n]));
assert(!g.error&&g.terminated&&g.total===g.consumed&&g.total===source.bytes&&!g.header.littleEndian);
const b=L.bodies(g);assert(b.length===1&&b[0].type==='solid');
const M=B.build(g),[F,E,V]=maps(g,N),t=topology(g,b[0],N),a=auditRaw(xt,g,N,b[0]);
const convex=certify(M,N,F,E,V,g),prism=prismAndMixed.prism(M,g,N,F,E,V);
const distances=checkedDistances(xt,g,N,b[0]);
const faces=M.faces.map(f=>{
 const r=check(f,M,N,F,E,V);
 return {id:f.id,transport:F.get(f.id)?.index,status:r.contain?.status??r.status??'refused',loops:r.loops};
});
console.log(JSON.stringify({h:scope.h,code:scope.code,config:scope.selection.selected,source:[source.streamDigest,source.expandedDigest],
  body:b[0].ptr,topology:t,analytic:a,distances,convex,prism,faces}));
