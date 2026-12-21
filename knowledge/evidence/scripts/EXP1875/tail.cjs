const reports=[];
const count=(stat,key)=>stat[key]=(stat[key]??0)+1;
for(const item of JSON.parse(fs.readFileSync(MAN))){
  const raw=fs.readFileSync(path.join(FIX,item.sha256+'.sldprt'));
  assert(raw.length===item.bytes&&hash(raw)===item.sha256);
  const A=L.archive(raw),choice=L.select(A);
  assert.deepEqual(choice.matching,[0]);assert(A.code===16000&&choice.ids.includes(0));
  const names=A.names.filter(n=>/^(?:Contents\/)?(?:Config-0-)?Partition$/i.test(n));
  assert.equal(names.length,1);
  const input=A.read(names[0]);const p=P.sections(input,0,codec);
  assert(!p.error&&p.out.length>=1&&p.out[0].kind==='partition');
  const xt=Buffer.from(p.out[0].body),g=X.parse(xt,true);
  assert(g.terminated&&!g.error&&g.total===g.consumed&&!g.header.littleEndian);
  const N=new Map(g.nodes.map(n=>[n.index,n])),members=L.bodies(g);
  assert(members.length===1&&members[0].type==='solid');
  const body=members[0], top=topology(g,body,N), M=B.build(g), [F,E,V]=maps(g,N);
  const surfaces={},curves={};
  for(const f of g.nodes.filter(n=>n.type===14)) count(surfaces,N.get(f.values.surface)?.name??'missing');
  for(const e of g.nodes.filter(n=>n.type===16&&n.values.owner===body.ptr)) count(curves,N.get(e.values.curve)?.name??'missing');
  const rawAudit=auditRaw(xt,g,N,body);
  const applicable=M.faces.some(f=>f.surface.type==='cylinder')&&M.faces.every(f=>['plane','cylinder'].includes(f.surface.type));
  const bands=applicable?M.faces.filter(f=>f.surface.type==='cylinder').map(f=>bandCheck(f,M,N,F,E,V)):[];
  const meridian=applicable?meridianCheck(M,g,N,F,E):null;
  reports.push({h:item.sha256,code:A.code,config:0,streamDigest:hash(input),expandedDigest:hash(xt),body:body.ptr,
      surfaces,curves,faceCount:M.faces.length,top,bands,meridian,rawAudit,convex:certify(M,N,F,E,V,g)});
}
console.log(JSON.stringify(reports.sort((a,b)=>a.h.localeCompare(b.h))));
