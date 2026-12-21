from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
k='uniform:step.every(v=>v===step[0])});'
assert s.count(k)==1
s=s.replace(k,k+'''
     const a0=a.K.extent[0];
     const bounded=(f)=>f.start>=n.start&&f.end<=n.end;
     assert(bounded(f));
     const layout=['original','extended'].map(v=>{
         const key=v+'_'+ax+'int',t=span(d,key),v0=d.values[key];
         assert(t?.kind==='i'&&t.end-t.start===16&&t.start>=d.start&&t.end<=d.end);
         const r=[xt.readDoubleBE(t.start),xt.readDoubleBE(t.start+8)];
         assert(r.every((x,j)=>Object.is(x===-3.14158e13?null:x,v0[j])));
         return r.map(x=>x===-3.14158e13?null:x);
     });
     codes.at(-1).detail={p:a.p,n:a.nc,K:xt.subarray(a0,a0+8*a.nk).toString('hex'),M:m,layout,
       shift:[-4,-2,2,4].filter(q=>f.start+q>=n.start&&f.end+q<=n.end).map(q=>[q,xt[f.start+q]===xt[f.start]])};
''')
print(s,end='')
