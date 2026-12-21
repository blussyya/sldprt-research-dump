"""Keep exact endpoint discrepancies separate from recorded precision fields."""
from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
a="rows=json.load(sys.stdin); prior=json.load(open(sys.argv[2])); out=[]; C=Counter()"
b="        dis=[compare_gap(p,q) for p,q in zip(Y,F)]"
c="print(json.dumps(dict(counts=dict(C),rows=out),separators=(',',':'),sort_keys=True))"
for k in (a,b,c):assert s.count(k)==1
s=s.replace(a,a+'\nprecision=[]')
s=s.replace(b,b+'''
        qp=src.get('precision')
        if qp:
            out0=[]
            for end,(xi,fi) in enumerate(zip(Y,F)):
                d2=sum((x-f)**2 for x,f in zip(xi,fi))
                named=[]
                for name,node,field,kind,off,word in [*qp['common'],qp['vertex'][end]]:
                    if kind=='f64':
                        n=num(bytes.fromhex(word))
                        comp=None if n is None or n<=0 else (d2<n*n)
                    else:comp=None
                    named.append([name,node,field,kind,off,word,comp])
                out0.append([end,dis[end],named])
            precision.append([i['edge'],i['fin'],i['trim'],out0])
''')
s=s.replace(c,'''
assert dict(counts=dict(C),rows=out)==json.load(open(sys.argv[3]))
assert len(precision)==4
print(json.dumps(dict(face=646,rows=precision),separators=(',',':'),sort_keys=True))
''')
sys.stdout.write(s)

