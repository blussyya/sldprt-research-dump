import json,lzma,sys
from pathlib import Path
p=Path(sys.argv[1]);h='d25151214661a6819a684041884a7424157e794c15575ab490902371f979dbb6'
a=[r for r in json.load(lzma.open(p/'EXP1670/scope.json.xz')) if r['h']==h and r['stream']==0 and r['frame']==24]
assert len(a)==1
print(json.dumps(dict(scope=a)))
