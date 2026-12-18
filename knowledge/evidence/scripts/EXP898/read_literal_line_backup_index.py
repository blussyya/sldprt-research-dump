"""Locate literal line-backup declarations in extracted feature streams."""
from pathlib import Path
import json
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP170'))
from names import inputs

NAME=b'moLineBackedUpData_c'
DECL=b'\xff\xff\x01\0'+struct.pack('<H',len(NAME))+NAME

def read(root,maps):
    out=[]
    for f in inputs(Path(root),Path(maps)):
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            for m in re.finditer(re.escape(DECL),s['data']):
                out.append(dict(file=f['sha'],version=f['version'],stream=s['id'],arc=m.start()))
    return sorted(out,key=lambda x:(x['file'],x['stream'],x['arc']))

if __name__=='__main__':
    print(json.dumps(read(*sys.argv[1:]),indent=2))
