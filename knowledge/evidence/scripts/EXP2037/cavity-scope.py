import json,lzma,sys
from pathlib import Path
p=Path(sys.argv[1]);h='010d17d51e0384bd0216ff139b84160728e70e4776a9c56d783af54dd1edc4f9'
def from_frame(e,n,k):
    a=json.load(lzma.open(p/f'EXP{e}'/n))
    return next(r for r in (a[k] if k else a) if r['h']==h)
m=from_frame(1448,'checked.json.xz','rows')
r=from_frame(1874,'final-proof.xz','frames')
c=json.load(lzma.open(p/'EXP1945/merged.json.xz'))['perSource']
known=next(x for x in c if isinstance(x,dict) and x.get('h')==h)
print(json.dumps({'membership':m,'spanProof':r,'strictOuter':known}))
