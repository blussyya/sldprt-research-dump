"""Join only design table states from configurations with a verified name."""
from collections import Counter
from io import BytesIO
import hashlib
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}')for x in (183,191)]
from arrays import inputs
from manager import features,headers,manager

root,maps,archive,workbook=map(Path,sys.argv[1:])
H='118a3cb020176df010d601ce87296bcb383ce4a672756d0b0c70b0a7a6f5c56d'
N=[r for r in json.loads(archive.read_text())if r['file']==H]
data=workbook.read_bytes()
assert len(data)==17774
ns={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with ZipFile(BytesIO(data))as z:
    assert sum(v.file_size for v in z.infolist())<1_000_000
    strings=[''.join(x.itertext())for x in ElementTree.fromstring(z.read('xl/sharedStrings.xml'))]
    sheet=ElementTree.fromstring(z.read('xl/worksheets/sheet1.xml'))
    rows={}
    for r in sheet.findall('.//x:row',ns):
        line={}
        for cell in r.findall('x:c',ns):
            value=cell.find('x:v',ns)
            if value is None or value.text is None:
                continue
            col=re.match(r'[A-Z]+',cell.get('r'))[0]
            line[col]=strings[int(value.text)]if cell.get('t')=='s'else value.text
        if line:
            rows[int(r.get('r'))]=line

columns={v.split('@',1)[1]:k for k,v in rows[2].items()if v.startswith('$STATUS@')}
table={r['A']:r for i,r in rows.items()if i>=3 and 'A'in r}
assert len(table)==58
for f in inputs(root,maps):
    if f['sha']!=H:
        continue
    S={s['type']:s for s in f['streams']}
    xml,_=features(S.get('Features',S.get('Features__ZLB')))
    names={i:n for _,_,_,_,i,_,n,_,_,_ in headers(S['CMgrHdr2']['data'],f['version'])[0]}
    assert {i:row['swName']for i,row in xml.items()}==names
    assert {i:n for _,_,_,i,n,_,_ in manager(S['CMgr']['data'])}==names
    assert set(table)==set(names.values())
    result=[]
    unlisted=[]
    for conf in N:
        cfg=int(re.search(r'Config-(\d+)',f['streams'][conf['stream']]['name'])[1])
        if cfg not in names:
            unlisted.append(cfg)
            continue
        source=table[names[cfg]]
        for r in conf['rows']:
            col=columns.get(r['name'])
            if col is None:
                continue
            token=source[col]
            expected={'U':1,'NI':0}[token]
            assert r['flag']==expected
            assert (r['heads']==0)==bool(expected)
            result.append(dict(config=cfg,stream=conf['stream'],feature=r['id'],state=expected,
                               tableToken=token,wordAt=r['end']+18,hasNativeFace=bool(r['heads'])))
    counts=Counter(r['state']for r in result)
    print(json.dumps(dict(file=H,packageSHA256=hashlib.sha256(data).hexdigest(),managerRows=len(names),
                          workbookRows=len(table),unlistedNativeArchives=sorted(unlisted),states=counts,
                          checked=sorted(result,key=lambda r:(r['config'],r['feature']))),indent=1))
    break
else:
    raise ValueError('Missing control fixture')
