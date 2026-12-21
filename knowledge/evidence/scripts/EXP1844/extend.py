from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
k="   const xyz=['point_1','point_2'].map(z=>rawReal(t,z,'v'));"
assert s.count(k)==1
s=s.replace(k,'''   const sense=(n)=>{
      const s=span(n,'sense');assert(s?.kind==='c'&&s.end===s.start+1&&s.start>=n.start&&s.end<=n.end);
      const a=String.fromCharCode(xt[s.start]);assert((a==='+'||a==='-')&&a===s.value&&a===n.values.sense); return a;
   };
   if(uv)uv.senses=[t,sp,c,h,a,b].map(sense);
'''+k)
print(s)
