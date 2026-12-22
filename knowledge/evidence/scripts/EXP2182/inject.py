from pathlib import Path
import sys

s, d = map(Path, sys.argv[1:])
a = (s / 'EXP1589/read.cjs').read_text().split('const records=[];', 1)[0]
b = (s / 'EXP1945/inspect.inc').read_text()
c = (d / 'inspect.inc').read_text()

def once(old, new):
    global b
    assert b.count(old) == 1, old
    b = b.replace(old, new)

once(' const count={},distinct={}', ' const slots=[],targets=[];\n const count={},distinct={}')
once('   for(const f of [o,u]){', '''   if(q.target===a.index){
      assert(q.precisionScope==='positive');
      const vv=[o,u].map(fin=>N.get(fin.values.vertex));
      const ff=[o,u].map(fin=>N.get(N.get(fin.values.loop)?.values.face));
      assert(vv.every(n=>n?.name==='VERTEX')&&ff.every(n=>n?.name==='FACE'));
      targets.push({id:a.index,finIds:[o.index,u.index],
          roles:reciprocalPrecision(a,o,u,N,ff[0],vv[0],bd),bothVertex:vv.map(n=>precision(n))});
   }
   for(const f of [o,u]){''')
once('     add(count,r.k);', '''     if(r.k!=='literal exact control'){
       const other=f===o?u:o;
       const a0=reciprocalPrecision(a,f,other,N,face,vertex,bd);
       const n=vec(A),rawDot=dot(subtract(vec(P),vec(O)),n);
       const compare=(slot,word)=>{
          if(slot[0]!=='positive')return null;
          const t=exact(word);
          return sign(rawDot*rawDot-t*t*norm(n));
       };
       const bodyWordCompare=compare(a0.bodyResolution,bd.values.res_linear);
       const vertexWordCompare=compare(a0.vertexTolerance,vertex.values.tolerance);
       slots.push({edge:a.index,fin:f.index,face:face.index,point:pt.index,carrier:carrier.index,
           cellExcludes:Boolean(r.effect),lowerDistanceBinMetres:r.lo,bodyWordCompare,vertexWordCompare,...a0});
     }
     add(count,r.k);''')
once(' records.push({h,group', ' precisionOutput.push({h,group,code:q.code,config:q.sel.selected,role:q.precisionScope,expected:q.expect,expectedOverlap:q.expectedOverlap,count,slots,targets});\n records.push({h,group')
once('if(!zeroOnly)assert(expectedFiles===1214);', "assert(expectedFiles===18&&precisionOutput.length===18);")
once('console.log(JSON.stringify(records.sort((a,b)=>a.h.localeCompare(b.h))));', 'console.log(JSON.stringify(precisionOutput.sort((a,b)=>a.h.localeCompare(b.h))));')
print(a+c+b, end='')
