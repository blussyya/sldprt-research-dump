from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
key='   rows.push({surface:b.index'
assert s.count(key)==1 and s.count('rat,dim,\n')==1
s=s.replace(key,"""   assert(directFace);
   const closed=['u','v'].map(k=>{
      const p=span(n,k+'_closed'),v=scalar(n,k+'_closed','l');
      assert(v!==null&&p.start>=n.start&&p.end<=n.end);
      return [p.start,v];
   });
   const seamAxis=axes.map(a=>[a.M.v[0]===a.p+1&&a.M.v[a.nk-1]===a.p+1,a.periodic]);
"""+key)
print(s.replace('rat,dim,\n','rat,dim,closed,seamAxis,controls:V.v,\n'),end='')
