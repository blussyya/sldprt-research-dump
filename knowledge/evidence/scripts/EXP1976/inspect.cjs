function kind(x){return x.type==='trimmed'?['trimmed',kind(x.basis)]:x.type;}
const qrows=[];
for(const [h,q]of proof){
 const raw=fs.readFileSync(path.join(NET,h+'.sldprt'));assert(hash(raw)===h);
 const M=graph(raw,q), G=M.sourceParsed, N=new Map(G.nodes.map(n=>[n.index,n]));
 const bodies=L.bodies(G).map(x=>[x.ptr,x.type,x.member,x.ambiguousMember]);
 const counts={};
 for(const f of M.faces)counts[f.surface.type]=(counts[f.surface.type]??0)+1;
 const e0=[...M.edges.values()];const e=Object.fromEntries([...new Set(e0.map(z=>JSON.stringify(kind(z.curve))))].map(k=>[k,e0.filter(z=>JSON.stringify(kind(z.curve))===k).length]));
 const nb=G.nodes.filter(n=>n.name==='B_CURVE').length;
 const nb2=G.nodes.filter(n=>n.name==='B_SURFACE').length;
 qrows.push({h,code:q.code,config:q.sel.selected,bodies,face:counts,edge:e,nativeBCurveRecords:nb,nativeBSurfaceRecords:nb2});
}
console.log(JSON.stringify(qrows));
