from pathlib import Path
import json,lzma,sys

S=Path(sys.argv[1])
raw=b''.join(p.read_bytes()for p in sorted((S/'EXP1593').glob('net.part*.xz')))
ref={(r['h'],r['i'],r['start'],r['end']):r['value'] for r in json.loads(lzma.decompress(raw))['rows'] if r['hit']}
keep=[]
for h,i,c,a,z,d,skips,counts,field in json.load(lzma.open(sys.argv[2]))['rows']:
    if field and field[4]:
        x,y,word,*_=field
        assert ref[h,i,x,y]==word
        keep.append([h,i,c,x,y,word])
assert len(keep)==8
print(json.dumps(dict(verified=keep),separators=(',',':')))
