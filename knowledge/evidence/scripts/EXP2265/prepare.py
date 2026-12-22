from pathlib import Path
import subprocess
import sys

S,D=map(Path,sys.argv[1:])
x=subprocess.check_output([sys.executable,'-B',str(S/'EXP2233/patch.py'),str(S)],text=True)
a=' const precision={EDGE:{},FACE:{},VERTEX:{},BODY:{}}'
assert x.count(a)==1
x=x.replace(a,(D/'trim-ownership.inc').read_text()+a)
a="     if(r.k!=='literal exact control'){"
assert x.count(a)==1
x=x.replace(a,a+'''
      const ep=val0(a,'tolerance'),vp=val0(vertex,'tolerance');
      const peer=f===o?u:o;
      const [_,eKind]=typedPointer(a,'curve');
      const [ownKind,ownJoined]=ownedFinCurve(f);
      const [peerKind,peerJoined]=ownedFinCurve(peer);
      const box=[eKind,ownKind,peerKind,ownJoined,peerJoined].join('/');
      add(trimOwnership,box);
      if(ep[0]==='positive'||vp[0]==='positive')
        localPrecision.push([a.index,f.index,face.index,vertex.index,eKind,ownKind,peerKind,ownJoined,peerJoined,ep[0],vp[0],r.effect]);
''')
a='count,distinct,precision,precisionStrict,expandedDigest:'
assert x.count(a)==1
print(x.replace(a,'count,distinct,precision,precisionStrict,trimOwnership,localPrecision,expandedDigest:'),end='')
