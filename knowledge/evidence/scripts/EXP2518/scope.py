import hashlib,json,lzma,subprocess,sys
from pathlib import Path
S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
def checked(p,h):
 b=p.read_bytes()
 assert hashlib.sha256(b).hexdigest()==h
 return b
if mode=='original':
 b=subprocess.check_output(['python3','-B',str(S/'EXP2181/rank.py'),str(S)],timeout=180)
 assert hashlib.sha256(b).hexdigest()=='e77a08ed2ff308dfe6cd2c6d3a651e68085f6e3a05ebd3d65e4712a3182ce2ba'
 rows=[r for r in json.loads(b)['rows'] if r[5:7]==['draftingStandard.framedNameCString','draftingExclusionList.prefixWordsUnknown'] and r[8]=='Config-N']
 assert len(rows)==149 and sum(r[4]-r[3]for r in rows)==38785
 prior=json.loads(lzma.decompress(checked(S/'EXP1593/original.json.xz','abd09b2a6a1e61b0fa542409c4c42695ff3533701d234d64d3ab5d55e6718479')))
 orig={(r['h'],r['i']):r for r in prior['rows']}
 W={}
 for h,i,c,a,z,*_ in rows:
  r=orig[h,i];assert (r['end'],r['z'],r['c'])==(a,z,c)
  W[h,i]=r
elif mode=='net':
 net=json.loads(lzma.decompress(b''.join(checked(S/f'EXP1593/net.part{k:02}.xz',h) for k,h in enumerate(('c345db7fbb00a88cadb8b90233f7e3829602be08ed0f9d795e8e6f44d65ddedf','4e4bbb26dec21386f5ffb373896cd027a29ec090d52308ac809990e2a2019209')))))
 W={(r['h'],r['i']):r for r in net['rows'] if r['z']-r['end'] in (229,257,261)}
 assert len(W)==590
else:
 raise ValueError(mode)
# Names and class strings are not needed in the scope file.
rows=[[h,i,{k:r[k]for k in ('start','end','z','c','digest')}] for (h,i),r in sorted(W.items())]
print(json.dumps(dict(rows=rows),sort_keys=True,separators=(',',':')))
