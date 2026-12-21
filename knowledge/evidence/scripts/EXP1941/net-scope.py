from pathlib import Path
from collections import Counter,defaultdict
import lzma,json,sys
s,r=map(Path,sys.argv[1:])
with lzma.open(s/'EXP1448/checked.json.xz','rt') as f:q=json.load(f)['rows']
N={x['h'][:8]:(x['h'],x['code']) for x in q if x['group']=='net' and (r/(x['h']+'.sldprt')).is_file()}
with lzma.open(s/'EXP1160/net-copied-native-words.json.xz','rt') as f:d=json.load(f)
C=defaultdict(Counter)
for h,i,a,k,*_ in d:
    if h in N and k in (40,74):
        C[N[h][1]][N[h][0]]+=1
keep=[]
for c,table in sorted(C.items()):
    keep.extend((h,c,-1,0,0) for h in sorted(table,key=lambda h:(-table[h],h))[:(12 if c==9000 else 2)])
assert keep
print(json.dumps(dict(rows=keep),separators=(',',':')))
