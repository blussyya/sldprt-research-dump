"""Compare non-mesh class and stream presence with stable cylinder strip modes."""
from collections import Counter,defaultdict
import json,re,struct,sys
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

report=Path(sys.argv[1])
tested={r['file']:(int(r['mode']),r['code'])for r in json.loads(report.read_text())if r['consistent']}
fields=defaultdict(set)
choice={}
literal=re.compile(rb'\xff\xff(.{4})([A-Za-z_][A-Za-z_0-9]{2,60}_c)',re.S)
banned=re.compile(r'displaylist|lwdata|preview|visualstate|glsnapshot|embedding|thumbnail|draw|display',re.I)
for folder in zip(sys.argv[2::2],sys.argv[3::2]):
 for f in inputs(*map(Path,folder)):
    H=f['sha']
    if H not in tested or H in choice:continue
    m,code=tested[H];choice[H]=m,code
    files=set()
    for s in f['streams']:
        kind=s['type']
        if banned.search(kind):continue
        files.add(('family',kind))
        for c in literal.finditer(s['data']):
            schema,w=struct.unpack('<2H',c[1]);n=c[2]
            if w==len(n)and not banned.search(n.decode()):
                files.add((kind,n.decode(),schema))
    for k in files:fields[k].add(H)
all0={h for h,x in choice.items()if x[0]==0};all1=set(choice)-all0
variants=[]
for f,H in fields.items():
    o0=len(H&all0);o1=len(H&all1)
    eq=(o0+len(all1)-o1, o1+len(all0)-o0)
    if abs(o0/len(all0)-o1/len(all1))<0.5:continue
    errs=sorted((H&all0)|(all1-H) if eq[1]>=eq[0] else (H&all1)|(all0-H))
    variants.append(dict(field=f,both=[o0,o1],best=max(eq),errors=len(errs)))
print(json.dumps(dict(files=len(choice),features=len(fields),samples=[len(all0),len(all1)],top=sorted(variants,key=lambda r:(-r['best'], tuple(map(str,r['field']))))[:30]),indent=1))
