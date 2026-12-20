"""Keep numeric comparators from the verified Features model links."""
import base64
import json
import lzma
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

doc={r['h']:r for f in sys.argv[1:] for r in json.load(lzma.open(f))['rows'] if r['status']=='agrees'}
ns='{http://www.solidworks.com/sw2003/schema}'
out={}
for line in sys.stdin:
    a=json.loads(line)
    r=doc.get(a['h'])
    if r is None:
        continue
    root=ET.fromstring(base64.b64decode(a['xml']))
    files={int(e.get('id')):int(e.get('swCreationTime')) for e in root.iter(ns+'swFile')
           if e.get('swCreationTime','').isdigit() and e.get('swDocType')=='PART'}
    model={int(e.get('id')):e for e in root.iter(ns+'swModel')}
    rec={}
    for e in root.iter(ns+'swConfiguration'):
        i=int(e.get('swID'))
        if i not in r['typedModels']:
            continue
        m=model[int(e.get('swModelRef'))]
        assert int(m.get('swConfigurationId'))==i
        n=int(m.get('swFileRef'))
        st=m.get('swLastModifiedStamp','')
        rec[i]=[files.get(n),int(st) if st.isdigit() else None]
    out[a['h']]=rec
print(json.dumps(out,sort_keys=True,separators=(',',':')))
