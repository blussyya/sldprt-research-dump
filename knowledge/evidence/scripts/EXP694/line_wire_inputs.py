"""Locate native wire frames near literal line references."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

NAME=b'moLineRef_w'
DECL=struct.pack('<HHH',65535,1,len(NAME))+NAME

def main(root,maps,out):
    counts=Counter()
    rows=[]
    for f in inputs(root,maps):
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            for m in re.finditer(re.escape(DECL),b):
                at=m.start()
                counts['declarations']+=1
                choices=[q for q in s['parts'] if q['mode']=='frame' and q['kind'] in ('plain','partition')
                         and 0<q['start']-at<1400]
                if len(choices)!=1:
                    continue
                q=choices[0]
                if q['rec'].get('16',{}).get('count')!=1 or q['rec'].get('30',{}).get('count')!=1 or '14' in q['rec']:
                    counts['nonwireFrame']+=1
                    continue
                counts['boundedWireCandidates']+=1
                rows.append([f['sha'],s['id'],f['version'],s['name'],at,q])
    out.write_text(json.dumps(sorted(rows),separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True,indent=2))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
