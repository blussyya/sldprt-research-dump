from pathlib import Path
from hashlib import sha256
import subprocess,sys

S,D=map(Path,sys.argv[1:3])
mode=sys.argv[3]
if mode=='native':
    base=(S/'EXP1730/read.cjs').read_text()
    old=(S/'EXP2451/audit.inc').read_text()
    q=subprocess.check_output(['git','-C',str(S),'show','835cf19ee19a7769f9dcc3c0b4b315e6a83a21fa:knowledge/evidence/scripts/EXP2496/archive.inc'])
    assert sha256(q).hexdigest()=='99d475aa2cdf832895ece5f3c9f2b2ff38aad199dd2256223e9e6bf925dc3715'
    probe=q.decode()
    a='      term.interval=checkInterval(e,v,other);\n'
    b='return {counts,body:body.index,member:memberships[0]??null,edges};'
    assert probe.count(a)==probe.count(b)==1
    probe=probe.replace(a,a+(D/'periodic.inc').read_text()).replace(b,'return {counts,body:body.index,member:memberships[0]??null,edges:edges.filter(e=>e.terms?.some(t=>t.periodicInput))};')
    i=old.index(' const hex=s=>');j=old.index(' const edgeRows=[];')
    probe=probe.replace(' /* intervalCheck */',old[i:j].replace('function inspect(e,f,other)','function checkInterval(e,f,other)'))
    a=base.index('function inspect(xt,g,t,proof){');z=base.index('let oleLib;',a)
    print(base[:a]+probe+base[z:],end='')
else:
    assert mode=='report'
    source=(D/'report.in').read_text()
    a=(S/'EXP2461/check.py').read_text();z=a.index('prior=json.load(open(sys.argv[1]))')
    b=(S/'EXP2478/check.py').read_text();i=b.index('def bernstein(');j=b.index('def radial_span(',i)
    print(source.replace('/* exactSpline */',a[:z]).replace('/* bernstein */',b[i:j]),end='')
