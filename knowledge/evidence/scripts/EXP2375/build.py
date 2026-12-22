from pathlib import Path
import sys

s, d, t = map(Path, sys.argv[1:])
for mode in ('original','net'):
    p = s/'EXP2012'/(mode+'-candidates.py')
    src = p.read_text()
    if mode == 'original':
        p = s/'EXP1645/read_footer.py'
        src = p.read_text().replace("if z-a<24 or struct.unpack_from('<I',b,z-12)[0]!=1:", "if z-a<24:")
        src = src.replace("if mode=='net':", "if mode in ('net','test'):")
        src = src.replace("if mode!='net'", "if mode not in ('net','test')")
        src = src.replace('struct.unpack_from(\'<2I\',b,z-8+d)',"struct.unpack_from('<3I',b,z-12+d)")
        src = src.replace("0<words[2][0]<65536 and 0<words[2][1]<1000000","0<words[2][1]<65536 and 0<words[2][2]<1000000")
        src = src.replace("words=words,width=width,digest=dig", "atom=words[2][1],face=words[2][2],guard=words[2][0],controls=words,width=width-8")
        src = src.replace("count=struct.unpack_from('<I',b,p+3)[0]","if p+7>e or b[p:p+3]!=bytes((2,0,0)):continue\n            count=struct.unpack_from('<I',b,p+3)[0]")
    else:
        src = src.replace(' or unpack_from("<I",b,a+28)[0]!=1','')
        src = src.replace('atom=atom,face=face,triples=triples,near=near','atom=atom,face=face,guard=unpack_from("<I",b,z-4)[0],controls=[unpack_from("<3I",b,z-4+j) for j in (-4,-2,0,2,4)],width=z-a')
    if mode=='original':
        src=src.replace("i=i,cfg=cfg,a=a,z=z,fid=fid", "i=i,cfg=cfg,a=a,z=z-8,fid=fid")
    (t/(mode+'.py')).write_text(src)
p=s/'EXP2012/check-native.cjs'; src=p.read_text()
aux=(s/'EXP2034/native.cjs').read_text()
roots=aux[aux.index('function whichBody('):aux.index('\n}',aux.index('function whichBody('))+2]
src=src.replace('const out=[];', 'const out=[];\n'+roots+'\n'+(d/'membership.inc').read_text())
src=src.replace('.out.map(q=>sha(q.body))','.out.map(q=>Buffer.from(q.body))').replace('dig.push(sha(chain.out[0].body))','dig.push(Buffer.from(chain.out[0].body))')
src=src.replace("const x=p.parsed;", "const raw=digest[kind][p.idx];if(!raw)continue;\n            const x=p.parsed;")
src=src.replace("if(a.type!==81||N.get(N.get(a.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;", "const def=N.get(a.values.definition), id=N.get(def?.values.identifier);\n                if(a.type!==81||def?.type!==80||id?.type!==79||id.values.string!=='FACE_ID_2001')continue;")
src=src.replace("const Fs=face.filter(f=>(N.get(f.values.shell)?.values.body??N.get(f.values.front_shell)?.values.body)===b.ptr);", "const Fs=face.filter(f=>whichBody(f,N)===b.ptr);")
src=src.replace("digest:digest[kind][p.idx],atom:b.atom", "digest:sha(raw),marker:membership(x,raw,N,b.ptr),roster:sha(JSON.stringify(Fs.map(f=>f.values.node_id).sort((a,b)=>a-b))),atom:b.atom")
a=src.index('      const own=index.get(q.cfg)'); z=src.index('\n    }\n}',a)
src=src[:a]+(d/'compare.inc').read_text()+src[z:]
src=src.replace("const out=[];", "const out=[], universe=[];")
src=src.replace("    for(const q of scope){", '''
    for(const [cfg,items]of index){
      for(const b of items)universe.push([h,cfg,b.kind,b.p,b.digest,b.ptr,b.marker,b.fs.length]);
    }
    for(const q of scope){''')
src=src.replace("JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a))",
                "JSON.stringify({rows:out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a),native:universe.sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)))})")
(t/'native.cjs').write_text(src)
