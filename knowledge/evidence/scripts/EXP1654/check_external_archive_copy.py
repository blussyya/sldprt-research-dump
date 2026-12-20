"""Compare the external reference to independently typed own-config objects."""
import base64
import json
from pathlib import Path
import re
import struct
import sys

S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP330'))
from external_document_spans import EXTERNAL, PARENT, read
sys.path.insert(0,str(S/'EXP170'))
from names import candidates, features_tag
from check_external_model_count import parse, records, strict

q,=[r for r in json.loads(Path(sys.argv[2]).read_text())['rows'] if r['agrees']]
with Path(sys.argv[3]).open() as f:
    a=json.load(f)
assert a['h']==q['h']
proof=None
for ln in sys.stdin:
    r=json.loads(ln)
    if r['h']!=q['h']:
        continue
    root=parse(r['xml'])
    p=strict(root)
    assert json.loads(json.dumps(p))==q['proof']
    _,files=records(root,'swHeader','swFile')
    _,models=records(root,'swModelList','swModel',False)
    mid,fid,_,feature,_=p['external'][0]
    extpath=files[fid].get('swPath')
    extcfg=models[mid].get('swConfigurationName')
    assert extpath and extcfg is not None
    def canonical(x):
        return x.replace('\\','/').casefold()
    def basename(x):
        return canonical(x).rsplit('/',1)[-1]
    def stem(x):
        return basename(x).removesuffix('.sldprt')
    rows=[]
    for sid,kind,data in a['rows']:
        b=base64.b64decode(data)
        refs=[]
        if kind=='rf':
            try:
                refs=list(candidates(b,features_tag(b)))
            except (AssertionError,IndexError,struct.error):
                pass
        for m in re.finditer(re.escape(EXTERNAL),b):
            r0=dict(stream=sid,kind=kind,at=m.start(),parent=bool(b[m.start()-len(PARENT):m.start()]==PARENT))
            before=[(x,z,k) for x,z,k,_ in refs if z<=m.start()]
            if before:
                at,z,k=max(before)
                r0.update(previousNodeId=k,previousNodeOffset=at,previousMatchesExternalFeature=k==feature)
            try:
                handles, strings, header, inline, label_at, end, cfg=read(b,m.end(),a['code'])
                r0.update(checked=True,inlineStrings=len(strings),end=end,
                          exactPath=extpath in strings,
                          caseSlashPath=canonical(extpath) in [canonical(x) for x in strings],
                          caseSlashConfiguration=canonical(extcfg)==canonical(cfg),
                          basenameMatch=basename(extpath) in [basename(x) for x in strings],
                          documentStemMatch=stem(extpath) in [stem(x) for x in strings],
                          nonemptyConfig=bool(cfg))
            except (AssertionError,IndexError,ValueError,struct.error):
                r0.update(checked=False)
            rows.append(r0)
    proof=dict(h=a['h'],externalFeature=feature,scope=q['pinned'],typedObjects=rows)
    break
assert proof is not None
print(json.dumps(proof,sort_keys=True,separators=(',',':')))
