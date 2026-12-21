from pathlib import Path
import subprocess,sys
s,d=map(Path,sys.argv[1:])
b=subprocess.check_output([sys.executable,'-B',str(s/'EXP1875/make.py'),str(s),str(s/'EXP1843')],text=True)
j=b.index('const reports=[];')
print(b[:j]);print('const dimensions=[];');print((s/'EXP1972/whole.inc').read_text().split(' assert(top.regions===2')[0]);w=(s/'EXP2078/whole.inc').read_text();assert w.count('caps:capProof')==1;print(w.replace('caps:capProof', 'geometryFingerprint:hash(Buffer.from(dimensions[dimensions.push(JSON.stringify([W,D,R,Z1-Z0].map(String)))-1])),caps:capProof'));print((d/'selected.inc').read_text())
