from collections import defaultdict
from pathlib import Path
import json,lzma,sys
r=Path(sys.argv[1])
def data(f):
    return json.loads(lzma.decompress((r/f).read_bytes()))
atlas=data('EXP186/atlas.json.xz')
all_selected=data('EXP1448/checked.json.xz')['rows']
net={x['h'][:8] for x in all_selected if x['group']=='net' and (x.get('native') or {}).get('faces')
     and len((x.get('sel') or {}).get('ids') or [])>=3}
assert not any(h in net and w==3 for h,_,_,_,w,*_ in data('EXP1160/net-copied-native-words.json.xz'))
selected={x['h'][:8]:x for x in all_selected
          if x['group']=='original' and (x.get('native') or {}).get('faces')
          and x['sel']['selected'] is not None and x['h'] in atlas
          and sum(t[0]=='Config-N-Partition' for t in atlas[x['h']][4])>=3}
wanted=defaultdict(list)
for h,i,a,t,w,words,_ in data('EXP1160/original-copied-native-words.json.xz'):
    if h not in selected or w!=3:
        continue
    q=selected[h];s=atlas[q['h']][4][i]
    assert s[0]=='Config-N-ResolvedFeatures' and t in (81,83)
    wanted[q['h']].append([i,a,t,words,s[1]])
assert len(wanted)==3 and sum(map(len,wanted.values()))==1201
print(json.dumps(dict(rows=[[h,sorted(v)] for h,v in sorted(wanted.items())]),separators=(',',':')))
