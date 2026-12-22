from pathlib import Path
import sys
s,d,t=map(Path,sys.argv[1:])
for mode in ('original','net'):
    p=s/'EXP2012'/f'{mode}-candidates.py'
    x=p.read_text()
    anchor='atom=atom,face=face'
    assert x.count(anchor)==1
    b='B' if mode=='original' else 'b'
    x=x.replace(anchor,anchor+f',gapWords=[[j,int.from_bytes({b}[a+j:a+j+4],"little")] for j in range(z-a-3)]')
    (t/(mode+'.py')).write_text(x)
src=(s/'EXP2012/check-native.cjs').read_text()
aux=(s/'EXP2034/native.cjs').read_text()
first=aux.index('function whichBody(')
roots=aux[first:aux.index('\n}',first)+2]
src=src.replace('const out=[];', 'const out=[];\n'+roots+'\n'+
    (s/'EXP2375/membership.inc').read_text()+'\n'+(d/'face.inc').read_text())
src=src.replace('.out.map(q=>sha(q.body))','.out.map(q=>Buffer.from(q.body))')
src=src.replace('dig.push(sha(chain.out[0].body))','dig.push(Buffer.from(chain.out[0].body))')
src=src.replace('const x=p.parsed;', 'const raw=digest[kind][p.idx];if(!raw)continue;\n            const x=p.parsed;')
src=src.replace('const Fs=face.filter(f=>(N.get(f.values.shell)?.values.body??N.get(f.values.front_shell)?.values.body)===b.ptr);',
    'const Fs=face.filter(f=>whichBody(f,N)===b.ptr);')
src=src.replace('digest:digest[kind][p.idx],atom:b.atom','digest:sha(raw),marker:membership(x,raw,N,b.ptr),atom:b.atom')
src=src.replace('attrs.get(f.index)??[]])','attrs.get(f.index)??[],ownFacePairs(x,raw,N,f)])')
a=src.index('      const own=index.get(q.cfg)')
z=src.index('\n    }\n}',a)
src=src[:a]+(d/'compare.inc').read_text()+src[z:]
(t/'native.cjs').write_text(src)
