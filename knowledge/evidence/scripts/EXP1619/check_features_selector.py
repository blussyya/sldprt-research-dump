"""Bind a marked configuration to its numeric model and physical source."""
import base64
from collections import Counter
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

members = {r['h']: r for r in json.loads(Path(sys.argv[1]).read_text())['rows']}
NS = '{http://www.solidworks.com/sw2003/schema}'


def uint(text):
    assert text and text.isascii() and text.isdecimal(), 'not decimal'
    val = int(text)
    assert val <= 0xffffffff
    return val


def listing(root, kind, item):
    parent, = root.findall(NS+kind)
    children = parent.findall(NS+item)
    assert len(children)==uint(parent.get('swObjCount'))==len(parent), 'list count '+kind
    return children


def marked(data):
    b = base64.b64decode(data)
    assert b'<!DOCTYPE' not in b.upper()
    root = ET.fromstring(b)
    assert root.tag == NS+'swSolidWorks', 'root namespace'
    partids = {uint(x.get('id')) for x in root.iter(NS+'swFile') if x.get('swDocType')=='PART'}
    models = {}
    model_list, = root.findall(NS+'swModelList')
    local_count=0
    for x in model_list:
        assert x.tag==NS+'swModel', 'model tag'
        i, ref = [uint(x.get(k)) for k in ('id','swFileRef')]
        assert i not in models, 'duplicate model id'
        cfg_text=x.get('swConfigurationId')
        if cfg_text=='-1':
            models[i] = (-1, ref, None)
            continue
        cfg=uint(cfg_text)
        flags=x.get('swConfigurationFlags')
        models[i] = (cfg, ref, int(flags) if flags is not None else None)
        local_count+=1
    assert uint(model_list.get('swObjCount')) in (len(models),local_count), 'model list count'
    checked = []
    names = set()
    cfgs = set()
    out = []
    documents=set()
    for x in listing(root,'swConfigurationList','swConfiguration'):
        i, cfg, ref = [uint(x.get(k)) for k in ('id','swID','swModelRef')]
        assert i not in names and i not in models and cfg not in cfgs, 'duplicate config or object id'
        names.add(i)
        cfgs.add(cfg)
        v = x.get('swMostRecentConfiguration')
        assert v in ('YES','NO'), 'not YES or NO'
        out.append((cfg, v=='YES'))
        model=models.get(ref)
        if model and model[0]==cfg and model[1] in partids:
            documents.add(model[1])
            checked.append((cfg,v=='YES',model[2]))
    assert len(documents)<=1, 'more than one PART document link'
    ys=[i for i,y in out if y]
    assert len(ys)==1, 'not one YES'
    return ys[0], checked, sorted(cfgs)


def mutation_tests(data, ids):
    source=ET.fromstring(base64.b64decode(data))
    def run(edit):
        root=ET.fromstring(ET.tostring(source))
        cfgs=listing(root,'swConfigurationList','swConfiguration')
        active,= [x for x in cfgs if x.get('swMostRecentConfiguration')=='YES']
        other=next(x for x in cfgs if x is not active)
        edit(root,active,other)
        try:
            a, links, _=marked(base64.b64encode(ET.tostring(root)))
        except (AssertionError, AttributeError, ValueError):
            return 'refused'
        if a not in {i for i,_,_ in links}:
            return 'noSameIdPartModel'
        if a not in ids:
            return 'markedNativeSourceAbsent'
        return 'disagreesWithPinnedSelection' if a!=3 else 'unchanged'
    def swap(root,a,b):
        a.set('swMostRecentConfiguration','NO')
        b.set('swMostRecentConfiguration','YES')
    def other_doc(root,a,b):
        head,=root.findall(NS+'swHeader')
        ET.SubElement(head, NS+'swFile', id='4001', swDocType='PART')
        model,=[x for x in root.iter(NS+'swModel') if x.get('id')==a.get('swModelRef')]
        model.set('swFileRef','4001')
    return {
        'duplicateYES':run(lambda _,a,b:b.set('swMostRecentConfiguration','YES')),
        'wrongNumericModelRef':run(lambda _,a,b:a.set('swModelRef',b.get('swModelRef'))),
        'missingModelRef':run(lambda _,a,b:a.set('swModelRef','4001')),
        'foreignPartRef':run(other_doc),
        'coherentDifferentYES':run(swap),
    }


rows=[]
counts=Counter()
for ln in sys.stdin:
    r=json.loads(ln); h=r['h']; m=members[h]
    s=m['sel']; ids=s['ids'] if s else []
    row=dict(h=h,group=m['group'],code=r['code'],ids=ids,selected=s['selected'] if s else None,
             flag=s['active'] if s else [],matching=s['matching'] if s else [],status=r['status'])
    try:
        if r['status']=='ok':
            tag, checked, cfgs=marked(r['xml'])
            d={i:flags for i,_,flags in checked}
            row.update(xml=tag,packed=r['packed'],xmlIds=cfgs,typedModels=sorted(d))
            if h.startswith('48e3b554'):
                row['mutations']=mutation_tests(r['xml'],ids)
            if tag not in d:
                row.update(status='noSameIdPartModel')
            elif tag not in ids:
                row.update(status='markedNativeSourceAbsent')
            else:
                row.update(status='agrees' if row['selected']==tag else 'disagrees',
                           sameFlagSiblings=[i for i in ids if i!=tag and d[tag] is not None and d.get(i)==d[tag]])
    except (ET.ParseError, AssertionError, AttributeError, TypeError, ValueError) as e:
        row['status']='xmlGuardRejected'
        row['refusal']=str(e).split(' (')[0]
    counts[row['status']]+=1
    rows.append(row)
print(json.dumps(dict(counts=counts,rows=sorted(rows,key=lambda r:r['h'])),
                 separators=(',', ':'),sort_keys=True))
