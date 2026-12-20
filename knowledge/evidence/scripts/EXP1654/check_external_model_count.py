"""Check the local model count when one PART model is only external."""
import base64
from collections import Counter
from copy import deepcopy
import json
import lzma
import sys
from xml.etree import ElementTree as ET

NS='{http://www.solidworks.com/sw2003/schema}'


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def u(text):
    check(bool(text) and text.isascii() and text.isdecimal(),'non-numeric ID')
    n=int(text)
    check(n<=0xffffffff,'ID exceeds u32')
    return n


def records(root, parent, child, counts=True):
    locations=root.findall(NS+parent)
    check(len(locations)==1,'missing or duplicate '+parent)
    section=locations[0]
    items=section.findall(NS+child)
    check(len(items)==len(section),'unexpected '+parent+' child')
    count=u(section.get('swObjCount'))
    if counts:
        check(count==len(items),parent+' count')
    keyed={}
    for x in items:
        i=u(x.get('id'))
        check(i not in keyed,'duplicate '+child+' ID')
        keyed[i]=x
    return count,keyed


def parse(text):
    b=base64.b64decode(text,validate=True)
    check(b'<!DOCTYPE' not in b.upper(),'doctype')
    root=ET.fromstring(b)
    check(root.tag==NS+'swSolidWorks','root class')
    return root


def numeric_external_candidate(root):
    models={m.get('id'):m for m in root.findall(NS+'swModelList/'+NS+'swModel')}
    for ext in root.findall(NS+'swExtFeatureList/'+NS+'swExtFeature'):
        m=models.get(ext.get('swModelRef'))
        if m is not None and (m.get('swConfigurationId') or '').isascii() and (m.get('swConfigurationId') or '').isdecimal():
            return True
    return False


def strict(root):
    _,files=records(root,'swHeader','swFile')
    declared,models=records(root,'swModelList','swModel',False)
    _,cfgs=records(root,'swConfigurationList','swConfiguration')
    _,refs=records(root,'swExtFeatureList','swExtFeature')
    vocab=list(files)+list(models)+list(cfgs)+list(refs)
    check(len(vocab)==len(set(vocab)),'non-unique XML object ID')
    local={}
    active=[]
    for i,x in cfgs.items():
        cid=u(x.get('swID'))
        mid=u(x.get('swModelRef'))
        check(cid not in local and mid not in local.values(),'duplicate local binding')
        m=models.get(mid)
        check(m is not None and u(m.get('swConfigurationId'))==cid,'local model ID mismatch')
        check('swConfigurationFlags' in m.attrib and 'swLastModifiedStamp' in m.attrib,'local model lacks typed metadata')
        check((m.get('swConfigurationFlags') or '').lstrip('-').isdigit(),'local model flags')
        u(m.get('swLastModifiedStamp'))
        mark=x.get('swMostRecentConfiguration')
        check(mark in ('YES','NO'),'active marker')
        if mark=='YES':
            active.append(cid)
        local[cid]=mid
    check(len(active)==1,'not one marked local configuration')
    check(declared==len(set(local.values())),'count is not locally bound model count')
    local_files={u(models[m].get('swFileRef')) for m in local.values()}
    check(len(local_files)==1,'local models have different PART documents')
    home,=local_files
    check(home in files and files[home].get('swDocType')=='PART','missing local PART document')
    extras=set(models)-set(local.values())
    check(bool(extras),'no extra models')
    by_model={}
    for x in refs.values():
        m=u(x.get('swModelRef'))
        check(m not in local.values(),'external feature refers to local model')
        check(m in extras and m not in by_model,'external model missing or multiply bound')
        by_model[m]=x
    check(set(by_model)==extras,'external model has no typed owner')
    external=[]
    external_files=set()
    for mid in sorted(extras):
        model=models[mid]
        ext=by_model[mid]
        f=u(model.get('swFileRef'))
        check(f!=home and f not in external_files and f in files and files[f].get('swDocType')=='PART',
              'external model lacks distinct PART document')
        check('swConfigurationFlags' not in model.attrib and 'swLastModifiedStamp' not in model.attrib,
              'external model has local metadata')
        cid=u(model.get('swConfigurationId'))
        check(ext.get('swFeatureType')=='MirrorStock','unverified external feature class')
        check(ext.get('swSuppressed') in ('0','1'),'external feature suppression encoding')
        external_files.add(f)
        external.append([mid,f,cid,u(ext.get('swID')),'MirrorStock'])
    return dict(selected=active[0],declared=declared,local=sorted(local.items()),localFile=home,external=external,
                modelRows=len(models))


def mutations(root):
    def run(tag,fn):
        x=deepcopy(root)
        ml=x.find(NS+'swModelList')
        cl=x.find(NS+'swConfigurationList')
        el=x.find(NS+'swExtFeatureList')
        header=x.find(NS+'swHeader')
        m0,m1=list(ml)
        f0,=list(el)
        c0,=list(cl)
        fn(ml,cl,el,header,m0,m1,f0,c0)
        try:
            strict(x)
        except ValueError as e:
            return [tag,str(e)]
        return [tag,'unexpectedly accepted']
    return [
        run('wrongDeclaredCount',lambda ml,*_:ml.set('swObjCount','2')),
        run('missingConfigurationModelRef',lambda *args:args[-1].set('swModelRef','3999')),
        run('externalAsLocal',lambda *args:args[-1].set('swModelRef',args[5].get('id'))),
        run('wrongExternalRef',lambda *args:args[-2].set('swModelRef',args[4].get('id'))),
        run('wrongExternalFileRef',lambda *args:args[5].set('swFileRef',args[4].get('swFileRef'))),
        run('externalWithoutOwner',lambda *args:(args[2].remove(args[-2]),args[2].set('swObjCount','0'))),
        run('unknownExternalFeatureType',lambda *args:args[-2].set('swFeatureType','NOT_VERIFIED')),
        run('externalWithLocalMetadata',lambda *args:args[5].set('swLastModifiedStamp','404')),
    ]


def main():
    baseline={r['h']:r for p in sys.argv[1:] for r in json.load(lzma.open(p))['rows']}
    out=[]; counts=Counter(); seen=set()
    for ln in sys.stdin:
        rec=json.loads(ln)
        h=rec['h']
        row=baseline[h]
        check(h not in seen,'duplicate replay file')
        seen.add(h)
        counts[row['group']+'Total']+=1
        if rec['status']!='ok':
            continue
        root=parse(rec['xml'])
        if not numeric_external_candidate(root):
            continue
        counts[row['group']+'Candidate']+=1
        try:
            proof=strict(root)
        except ValueError as e:
            counts[row['group']+'StrictRefused']+=1
            out.append(dict(h=h,status='strictRefused',reason=str(e),prior=row['status']))
            continue
        selected=proof['selected']
        good=selected==row['selected'] and selected in row['ids'] and row['flag']==[selected] and row['matching']==[selected]
        counts[row['group']+'IndependentlyCorroborated']+=good
        out.append(dict(h=h,code=row['code'],prior=row['status'],reason=row.get('refusal'),
                        pinned=row['selected'],physical=row['ids'],flag=row['flag'],header=row['matching'],
                        proof=proof,agrees=good,mutations=mutations(root) if h.startswith('2300f35c') else []))
    check(seen==set(baseline),'incomplete replay')
    print(json.dumps(dict(counts=counts,rows=sorted(out,key=lambda r:r['h'])),sort_keys=True,separators=(',',':')))


if __name__=='__main__':
    main()
