from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
k='   rows.push({surface:b.index'
assert s.count(k)==1
s=s.replace(k,'''   if(!axes.some(a=>a.periodic))continue;
   assert(directFace);
   const periodicAudit={controls:V.v,knots:axes.map(a=>a.K.v.slice(0,a.nk).flatMap((x,i)=>Array(a.M.v[i]).fill(x))),interval:{}};
   for(const a of ['u','v'])for(const t of ['original','extended']){
      const k=t+'_'+a+'int',p=span(d,k);assert(p.kind==='i'&&p.end-p.start===16&&p.start>=d.start&&p.end<=d.end);
      const r=[xt.readDoubleBE(p.start),xt.readDoubleBE(p.start+8)];assert(r.every((x,i)=>Object.is(x,d.values[k][i])));
      periodicAudit.interval[k]=r;
   }
'''+k)
print(s.replace('rat,dim,','rat,dim,periodicAudit,'),end='')
