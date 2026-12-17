"""EXP-208. Distinguish the archived unit word from the display unit property."""
import gzip
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

BASE=Path(__file__).resolve().parent.parent
for n in (170,172,191,195,207):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from databases import database
from manager import headers
from names import inputs
from parameters import NUMBER, keyword
from units import table

LIN={0:0.001,1:0.01,2:1.,3:0.0254,4:0.3048,6:1e-10,7:1e-9,8:1e-6,9:.0000254,10:2.54e-8}
ANG={0:math.pi/180,3:1.}


def compare(s,labels,units,counts):
    for obj in database(s,Counter())[0].values():
        text=obj[b'cadText'].decode('utf-8')
        values=labels.get(text,set())
        if len(values)!=1:
            continue
        w,=values
        _,literal,mark=NUMBER.fullmatch(w).groups()
        literal=literal.replace(',','.')
        v=float(literal)
        decimals=len(literal.partition('.')[2])
        tolerance=.5*10**(-decimals)+1e-10
        dim,=obj[b'dimItems']
        value=dim[b'value']
        if value==0 or v==0:
            continue
        subtype=dim[b'dimSubType']
        if subtype==b'Angle':
            unit=units['SW_UnitsAngular']
            scale=ANG.get(unit)
            group=counts[f'angle/{unit}']
        elif subtype in (b'Linear',b'Radial',b'Diameter') and not mark:
            unit=units['SW_UnitsLinear']
            scale=LIN.get(unit)
            group=counts[f'length/{unit}']
        else:
            continue
        group['comparable']+=1
        if scale is None:
            group['unsupported']+=1
        else:
            delta=abs(value-v*scale)
            group['withinPrintedRounding']+=delta<=tolerance*scale
            if delta>tolerance*scale:
                yield [unit,v,value,subtype.decode(),decimals]


def main(root,maps,path):
    seen=set()
    stats=Counter()
    pairs=defaultdict(Counter)
    measured=defaultdict(Counter)
    raw=[]
    diff=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        ss={t['type']:t for t in f['streams']}
        x=ss.get('ISolidWorksInformation.xml')
        if not x or 'CMgrHdr2' not in ss:
            continue
        active,=[r[4] for r in headers(ss['CMgrHdr2']['data'],code)[0] if r[3]]
        s=next((t for t in f['streams'] if t['name'].split('/')[-1]==f'Config-{active}'),None)
        if s is None:
            stats['noActiveConfigurationStream']+=1
            continue
        values={t.get('name'):int(t[0].text) for t in ET.fromstring(x['data']).iter()
                if t.get('name','').startswith('SW_Units') and len(t)==1 and t[0].tag.endswith('}i4')}
        if 'SW_UnitsLinear' not in values:
            stats['noNumericUnitProperties']+=1
            continue
        _,_,_,_,_,tags,rows=table(s['data'],code)
        length=[y for y in rows if y[0]<tags[1][0]]
        angle=next(y for y in rows if y[3]=='moAngleUserUnits_c')
        targets=[('SW_UnitsLinear',length[0]),('SW_UnitsAngular',angle)]
        if len(length)>1:
            targets.append(('SW_UnitsDualLinear',length[1]))
        items=[]
        for label,record in targets:
            a,z,words,name=record
            unit=values[label]
            pairs[label][f'{words[0]}/{unit}']+=1
            items.append([label,a,words[0],unit])
        stats['comparedConfigurations']+=1
        pmi=ss.get('PMISemanticDataDB')
        k=ss.get('KeyWords',ss.get('KeyWords__ZLB'))
        if pmi and k:
            _,names=keyword(k)
            for item in compare(pmi,names,values,measured):
                diff.append([sha,*item])
        raw.append([sha,s['id'],x['id'],items])
    data=json.dumps(raw,separators=(',',':')).encode()
    path.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(files=len(seen),totals=stats,pairs=pairs,dimensions=measured,unmatched=diff,
                          rangesSHA256=hashlib.sha256(data).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
