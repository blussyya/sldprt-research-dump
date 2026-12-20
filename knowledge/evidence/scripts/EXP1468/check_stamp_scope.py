import base64, collections as C, json, struct, sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1])/'EXP210'))
from header_logs import read
q=C.defaultdict(C.Counter);rows=[]
for line in sys.stdin:
    f=json.loads(line); s=f.get('stamps')
    if not s:continue
    for i,data in [[-1,f.get('head')],*f['models']]:
        if not data:continue
        b=base64.b64decode(data)
        try: e,*_=read(b,f['code'])
        except (AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error): continue
        loc=[[n-e for n in range(e,min(len(b)-3,e+512)) if struct.unpack_from('<I',b,n)[0]==v] if v else [] for v in s]
        k=q[f['group'],f['code'],i==-1]
        k['checked']+=1
        for w,l in enumerate(loc):
            for off in l:k[f'{w}:{off}']+=1
        rows.append([f['h'],f['group'],f['code'],i,e,loc])
print(json.dumps({'counts':{str(k):v for k,v in sorted(q.items())},'rows':sorted(rows)},separators=(',',':')))

