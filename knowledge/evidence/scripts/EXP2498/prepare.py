from pathlib import Path
from hashlib import sha256
import subprocess,sys

S,D=map(Path,sys.argv[1:3]);mode=sys.argv[3]
def frozen(commit,path,digest):
    q=subprocess.check_output(['git','-C',str(S),'show',commit+':knowledge/evidence/scripts/'+path])
    assert sha256(q).hexdigest()==digest
    return q.decode()
pin='16ed7fa793100a81510477fb1dcfe35d15fa148e'
if mode=='native':
    base=(S/'EXP1730/read.cjs').read_text();old=(S/'EXP2451/audit.inc').read_text()
    probe=frozen('835cf19ee19a7769f9dcc3c0b4b315e6a83a21fa','EXP2496/archive.inc','99d475aa2cdf832895ece5f3c9f2b2ff38aad199dd2256223e9e6bf925dc3715')
    hook=frozen(pin,'EXP2497/periodic.inc','34d99d93dc1267445a210129e20d19bca42ff98962d8e7064741d4f47fb8c895')
    k='chart:packChart(H),peerScope:faceScope(other),peerFace:peerFace?.index??null,peerHost:packChart(peerHost),peerStoredHost:ptr(peerSP,\'surface\')};\n'
    assert hook.count(k)==1
    hook=hook.replace(k,k+(D/'spun.inc').read_text())
    a='      term.interval=checkInterval(e,v,other);\n'
    b='return {counts,body:body.index,member:memberships[0]??null,edges};'
    assert probe.count(a)==probe.count(b)==1
    probe=probe.replace(a,a+hook).replace(b,'return {counts,body:body.index,member:memberships[0]??null,edges:edges.filter(e=>e.terms?.some(t=>t.periodicInput))};')
    i=old.index(' const hex=s=>');j=old.index(' const edgeRows=[];')
    probe=probe.replace(' /* intervalCheck */',old[i:j].replace('function inspect(e,f,other)','function checkInterval(e,f,other)'))
    a=base.index('function inspect(xt,g,t,proof){');z=base.index('let oleLib;',a)
    print(base[:a]+probe+base[z:],end='')
else:
    assert mode=='report'
    source=(D/'report.in').read_text()
    old=frozen(pin,'EXP2497/report.in','2c87f404dc03bf17b7595060b9857f4679afe0e92824b6c8ce80c879502e8ef6')
    a=(S/'EXP2461/check.py').read_text();z=a.index('prior=json.load(open(sys.argv[1]))')
    b=(S/'EXP2478/check.py').read_text();i=b.index('def bernstein(');j=b.index('def radial_span(',i)
    old=old.replace('/* exactSpline */',a[:z]).replace('/* bernstein */',b[i:j])
    print(source.replace(' /* exactSpline */',a[:z]).replace('/* oldReport */',repr(old)),end='')
