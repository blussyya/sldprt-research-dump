"""Check typed schema references between the old header and compact graph."""
import base64
from collections import Counter
import hashlib
import json
import lzma
from pathlib import Path
import re
import struct
import sys
S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
sys.path.insert(0,str(S/'EXP191'))
from manager import manager,headers,string

CLASS=b'\xff\xff\x01\x00\x12\x00moSwiftSchemaRef_c'
SCHEMA=b'\xff\xff\x01\x00\x0f\x00moSwiftSchema_c\xff\xff\x01\x00\x0c\x00moNodeName_c'
EMPTY=b'\xff\xfe\xff\0'
SWIFT=re.compile(r'SWIFT/Config-?(\d+)-Schema(\d+)$',re.I)
ct=Counter()
v=Counter()
scope={}
target={}
out=[]
framing=[]
if mode=='original':
    target={(h,i):(a,z)for h,i,c,a,z in json.load(open(sys.argv[3]))}
else:
    original=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
    for q in json.load(lzma.open(S/'EXP1240/net-clock-prefix.json.xz'))['rows']:
        if q['file'] not in original and q['stampMatches'] and q['detailMatches']:
            scope.setdefault((q['file'],q['stream']),[]).append(q['stampAt']+4)
for line in sys.stdin:
    h,c,rows=json.loads(line)
    streams={n.lower():(i,base64.b64decode(v))for i,n,v in rows}
    i,B=streams.get('cmgr',streams.get('contents/cmgr'))
    targets=[target.pop((h,i))] if (h,i) in target else [(p,min(len(B),p+550))for p in scope.get((h,i),[])]
    if not targets:continue
    swift={tuple(map(int,m.groups())):(j,b)for n,(j,b)in streams.items() if (m:=SWIFT.fullmatch(n))}
    _,H=streams.get('cmgrhdr2',streams.get('contents/cmgrhdr2'))
    by_cfg={row[4]:row for row in headers(H,c)[0]}
    names=manager(B)
    for a,z in targets:
        owner=next((r for r in reversed(names)if r[0]<a),None)
        if owner is None:continue
        cfg=owner[3];head=by_cfg.get(cfg)
        if head is None or owner[4]!=head[6]:continue
        stop=next((r[0]for r in names if r[0]>a),len(B));z=min(z,stop)
        ct['scoped']+=1
        empty=B[a+144:a+152]==EMPTY*2
        ct['twoEmptyStrings']+=empty
        if not empty:continue
        framing.append([h,i,a+144,a+152])
        at=a+284
        if B[at:at+len(CLASS)]!=CLASS:continue
        start=at+len(CLASS)
        assert B.startswith(EMPTY[:3],start)
        end,value=string(B,start)
        if end+12>z:continue
        x,y,third=struct.unpack_from('<III',B,end)
        s=swift.get((cfg,1))
        schema_typed=s and s[1].startswith(struct.pack('<I',c)+SCHEMA)
        schema_name=schema_typed and s[1][43:43+end-start]==B[start:end]
        schema_wrong=sum(val[43:43+end-start]==B[start:end] for key,(_,val) in swift.items() if key!=(cfg,1))
        shift_schema=sum(s[1][43+d:43+d+end-start]==B[start:end] for d in (-4,-2,2,4)) if s else 0
        any_name=[k for k,r in by_cfg.items()if value in (r[6],r[7]) and value]
        shifted=sum(B[at+d:at+d+len(CLASS)]==CLASS for d in (-4,-2,2,4))
        assert shifted==0
        v[c]+=1
        ct['sameConfigName']+=value==head[6]
        ct['sameConfigAlias']+=value==head[7] and bool(value)
        ct['otherConfigMatches']+=any(k!=cfg for k in any_name)
        ct['uniqueNameAmongSiblings']+=any_name==[cfg] and len(by_cfg)>1
        ct['sameNumericSchema1']+=s is not None
        ct['typedNumericSchema1']+=bool(schema_typed)
        ct['schemaNameCopy']+=bool(schema_name)
        ct['otherSchemaNameMatches']+=schema_wrong
        ct['shiftedSchemaNameMatches']+=shift_schema
        ct['allFirstTwoWordsOne']+=x==y==1
        ct['thirdIsConfigId']+=third==cfg
        ct['thirdIsSchemaOrdinal']+=third==1
        ct['thirdIsSchemaStreamIndex']+=s is not None and third==s[0]
        out.append(dict(h=h,stream=i,code=c,config=cfg,start=at,name=[start,end],
            exactName=value==head[6],sameSchema=s and s[0],schemaNameCopy=bool(schema_name), schemaHash=s and hashlib.sha256(s[1]).hexdigest(),
            thirdMatchesId=third==cfg,hasSameNameSibling=any(k!=cfg for k in any_name)))
assert not target
print(json.dumps(dict(counts=ct,versions=v,emptyFrames=sorted(framing),rows=sorted(out,key=lambda x:(x['h'],x['stream'],x['start']))),sort_keys=True,separators=(',',':')))
