from pathlib import Path
import sys
S=Path(sys.argv[1])
p=S/'EXP1645/check_footer_native.cjs'
s=p.read_text()
a="const face=x.nodes.filter(f=>f.type===14);"
assert s.count(a)==1
s=s.replace(a,a+"""
            const stats=new Map();
            for(const f of face){
              const w=f.values, a=attrs.get(f.index)??[];
              const sh=N.get(w.shell), r=N.get(sh?.values.region), body=N.get(sh?.values.body??r?.values.body);
              const nn=N.get(w.surface), other=N.get(w.front_shell);
              const fields={facePtr:f.index,faceNode:w.node_id,faceLoop:w.loop,faceSurface:w.surface,
                            faceNext:w.next,facePrev:w.previous,faceShell:w.shell,faceFrontShell:w.front_shell,
                            surfaceNativeIndex:nn?.index,surfaceType:nn?.type,bodyPtr:body?.index,bodyHighest:body?.values.highest_node_id,
                            shellNativeId:sh?.values.node_id,frontShellNativeId:other?.values.node_id,
                            faceNameOwner:a.map(v=>v[0]),faceNameSecond:a.map(v=>v[1]),faceNameSuffix:a.flatMap(v=>v.slice(2))};
              stats.set(f.index,Object.fromEntries(Object.entries(fields).filter(([k,v])=>Number.isInteger(v)||Array.isArray(v)&&v.length)));
            }
""")
a="fs:Fs.map(f=>[f.index,f.values.node_id??null,attrs.get(f.index)??[]])});"
assert s.count(a)==1
s=s.replace(a,"fs:Fs.map(f=>[f.index,f.values.node_id??null,attrs.get(f.index)??[],stats.get(f.index)])});")
start=s.index("        const tests=[];");stop=s.index("        out.push(",start)
s=s[:start]+"""
        const tests=[];
        for(const [cfg,bs] of index){
          const [atom,node]=q.words[2];
          const bodies=bs.filter(b=>b.atom===atom&&b.member===1);
          const rows=[];
          for(const b of bodies)for(const f of b.fs.filter(f=>f[1]===node)){
             const scores={},shifted={};
             for(const [k,v] of Object.entries(f[3])){
                const p=[v].flat().filter(Number.isInteger);
                scores[k]=q.gapWords.map(w=>p.includes(w));
                shifted[k]=q.headControls.map(w=>p.includes(w));
             }
             const used={};
             for(const [role,j]of [['anyOtherSameBodyFacePtr',0],['anyOtherSameBodyFaceNode',1]]){
                const p=new Set(b.fs.filter(t=>t[0]!==f[0]).map(t=>t[j]));
                used[role]=q.gapWords.map(w=>p.has(w));
             }
             rows.push({kind:b.kind,frame:b.p,payload:b.digest,body:b.ptr,face:f[0],scores,shifted,used});
          }
          if(rows.length)tests.push({cfg,rows});
        }
"""+s[stop:]
print(s,end='')
