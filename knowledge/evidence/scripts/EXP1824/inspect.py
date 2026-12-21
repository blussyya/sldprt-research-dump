from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
k='...planarTrim(t,sp,host,F,Q),precision:'
assert s.count(k)==1
patch="""...planarTrim(t,sp,host,F,Q),orderedNativeVertices:(()=>{
         if(e.index!==1249||![1509,1521].includes(t.index))return null;
         const v=[to(q,'vertex'),to(f,'vertex')];
         assert(v.every(x=>x?.type===18&&ptr(x,'owner')===b)&&v[0].index!==v[1].index);
         const sense=[f,q].map(x=>{
             const a=span(x,'sense'); assert(a.kind==='c'&&a.end===a.start+1&&a.start>=x.start&&a.end<=x.end);
             const c=String.fromCharCode(xt[a.start]); assert(c===x.values.sense&&c===a.value&&['+','-'].includes(c));
             return c;
         });
         assert(sense[0]!==sense[1]);
         return [v.map(x=>x.index),sense[0]];
       })(),precision:"""
print(s.replace(k,patch),end='')
