"""Map MATERIALTREE XML and compare resolved density with its CAD configuration."""
from collections import Counter, defaultdict
from pathlib import Path
from xml.parsers import expat
import json
import math
import re
import struct
import sys

S = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S/f'EXP{n}') for n in (1178,191)]
from read_configuration_materials import fields, inputs
from manager import headers

NAME = re.compile(r'[A-Za-z_][\w.:\-]*')
XMLSPACE = ' \t\r\n'
DENSITY_TOL = 1e-12
NATIVE_SHIFTS = (-4,-2,2,4)
MAX_BYTES = 1<<20
SCOPES = {'materials','curves','point','configurationslist','configuration',
          'classification','material','shaders','pwshader','pwshader2','cgshader','cgshader2',
          'swtexture','swatchcolor','Optical','xhatch','physicalproperties','materialcurve',
          'materialmodel','data','custom','prop','sheetmetalOption','sheetmetalThicknessRange',
          'DENS','EX','SIGXT','NUXY','KX','C','GXY','SIGYLD','ALPX','SIGXC','RK'}


def fail(reason):
    raise ValueError(reason)


def close(a,b):
    return math.isfinite(a) and math.isfinite(b) and abs(a-b)<=DENSITY_TOL*max(abs(b),1.)


def read_xml(raw, base=0):
    if not raw.startswith(b'\xff\xfe') or len(raw)%2 or len(raw)>MAX_BYTES:
        fail('UTF-16LE BOM or size')
    xml=raw[2:].decode('utf-16le')
    offsets=[2]
    for ch in xml:
        offsets.append(offsets[-1]+(4 if ord(ch)>0xffff else 2))

    parser=expat.ParserCreate()
    events=[]
    doc_decl=[]

    def start(name,attrs):
        events.append(('start',name,parser.CurrentByteIndex,attrs))

    def end(name):
        events.append(('end',name,parser.CurrentByteIndex,None))

    parser.XmlDeclHandler=lambda v,e,s:doc_decl.append((v,e,s))
    parser.StartElementHandler=start
    parser.EndElementHandler=end
    parser.StartDoctypeDeclHandler=lambda *_:fail('doctype')
    parser.EntityDeclHandler=lambda *_:fail('entity declaration')
    parser.ExternalEntityRefHandler=lambda *_:0
    parser.Parse(raw,True)
    if len(doc_decl)!=1:
        fail('XML declaration count')
    spans=[]
    rows=[]
    event=iter(events)
    stack=[]

    def add(a,z,label):
        if a<z:
            spans.append([base+offsets[a],base+offsets[z],label])

    def consume(p):
        q=p
        while q<len(xml) and xml[q] in XMLSPACE:
            q+=1
        add(p,q,'xmlWhitespace')
        return q

    if not xml.startswith('<?xml '):
        fail('XML declaration start')
    q=xml.find('?>',5)
    if q<0:
        fail('XML declaration end')
    spans.append([base,base+2,'utf16LittleEndianBOM'])
    add(0,q+2,'xmlDeclaration')
    p=q+2
    while p<len(xml):
        p=consume(p)
        if p==len(xml):
            break
        if xml.startswith('<!--',p):
            q=xml.find('-->',p+4)
            if q<0:
                fail('comment end')
            add(p,q+3,'xmlCommentUnknown')
            p=q+3
            continue
        if xml.startswith('</',p):
            m=NAME.match(xml,p+2)
            evt=next(event,())
            if not m or not stack or stack[-1][0]!=m[0] or evt[:3]!=('end',m[0],offsets[p]):
                fail('independent XML end event')
            local=m[0].rsplit(':',1)[-1]
            add(p,p+2,'xmlTagDelimiter')
            add(p+2,m.end(),'elementName.'+(local if local in SCOPES else 'other'))
            p=consume(m.end())
            if not xml.startswith('>',p):
                fail('XML end marker')
            add(p,p+1,'xmlTagDelimiter')
            old,idx=stack.pop()
            rows[idx][4]=base+offsets[p+1]
            p+=1
            continue
        if not xml.startswith('<',p):
            fail('nonwhitespace element text')
        m=NAME.match(xml,p+1)
        evt=next(event,())
        if not m or evt[:3]!=('start',m[0],offsets[p]):
            fail('independent XML start event')
        local=m[0].rsplit(':',1)[-1]
        add(p,p+1,'xmlTagDelimiter')
        add(p+1,m.end(),'elementName.'+(local if local in SCOPES else 'other'))
        idx=len(rows)
        node=[local,stack[-1][1] if stack else None,base+offsets[p],None,None,{}]
        rows.append(node)
        p=m.end()
        attrs=evt[3]
        while p<len(xml):
            p=consume(p)
            if xml.startswith('/>',p):
                add(p,p+2,'xmlTagDelimiter')
                p+=2
                node[3]=node[4]=base+offsets[p]
                if next(event,())[:3]!=('end',m[0],offsets[p]):
                    fail('independent short XML end event')
                break
            if xml.startswith('>',p):
                add(p,p+1,'xmlTagDelimiter')
                p+=1
                node[3]=base+offsets[p]
                stack.append((m[0],idx))
                break
            k=NAME.match(xml,p)
            if not k or k[0] not in attrs:
                fail('independent XML attribute')
            add(p,k.end(),'xmlAttributeName')
            q=consume(k.end())
            if not xml.startswith('=',q):
                fail('XML attribute equals')
            add(q,q+1,'xmlAttributeDelimiter')
            q=consume(q+1)
            qmark=xml[q:q+1]
            if qmark not in ('"',"'"):
                fail('XML attribute quote')
            z=xml.find(qmark,q+1)
            if z<0:
                fail('XML attribute end quote')
            add(q,q+1,'xmlAttributeDelimiter')
            add(q+1,z,'xmlAttributeValueUnknown')
            add(z,z+1,'xmlAttributeDelimiter')
            node[5][k[0]]=(attrs[k[0]],base+offsets[q+1],base+offsets[z])
            p=z+1
        if set(node[5])!=set(attrs):
            fail('attribute event count')
    if stack or next(event,()) or not rows or rows[0][0]!='materials':
        fail('complete materials tree')
    if any(p!=q for (_,p,_),(q,_,_) in zip(spans,spans[1:])):
        fail('XML byte continuity')
    if spans[0][0]!=base or spans[-1][1]!=base+len(raw):
        fail('XML byte coverage')
    return rows,spans


def get_attrs(row):
    return {k:v[0] for k,v in row[5].items()}


def config_witness(f):
    s=next((s for s in f['streams'] if s['type']=='CMgrHdr2'),None)
    names=defaultdict(list)
    records={}
    if s is not None:
        try:
            cfg,_=headers(s['data'],f['version'])
            for r in cfg:
                names[r[6]].append((r[4],bool(r[3])))
        except (ValueError,AssertionError,struct.error,UnicodeError,IndexError):
            pass
    for _,i,_,_,_,_,spans in fields(f,defaultdict(Counter)):
        s=f['streams'][i]
        key=int(s['name'].split('-')[-1])
        pos=next(a for a,z,k in spans if k=='densityKgPerCubicMetre')
        b=s['data']
        value=struct.unpack_from('<d',b,pos)[0]
        records[key]=(i,pos,value,[struct.unpack_from('<d',b,pos+k)[0]for k in NATIVE_SHIFTS])
    return names,records


def material_check(rows, raw, f, C):
    names,native=config_witness(f)
    node_children=defaultdict(list)
    for j,r in enumerate(rows):
        node_children[r[1]].append(j)
    mats=defaultdict(list)
    cases=[]
    verified=defaultdict(set)
    curves=[]
    verified_density=set()
    for j,r in enumerate(rows):
        local=r[0]
        if local=='material' and r[1] is not None and rows[r[1]][0]=='classification':
            att=get_attrs(r)
            for k in ('name','matid'):
                if att.get(k):
                    mats[k,att[k]].append(j)
            C['materialElements']+=1
        if local=='curves' and r[1]==0:
            points=[get_attrs(rows[i]) for i in node_children[j] if rows[i][0]=='point']
            if all(k in point for point in points for k in ('x','y')):
                try:
                    values=[(float(x['x']),float(x['y']))for x in points]
                    ok=values==[(1.,1.),(2.,1.),(3.,1.)]
                except ValueError:
                    ok=False
                curves.append([r[2],len(points),ok])
                C['curveNumberTriples']+=len(points)==3
                C['curveFixedPointLists']+=ok
    for j,r in enumerate(rows):
        if not (r[0]=='configuration' and r[1] is not None and
                rows[r[1]][0]=='configurationslist'):
            continue
        C['configurationElements']+=1
        att=get_attrs(r)
        name,ref=att.get('name'),att.get('material')
        if not name or not ref:
            C['configurationWithoutMaterialAssignment']+=1
            cases.append([r[2],'unassigned'])
            continue
        cad=names.get(name,[])
        C['uniqueCADConfigurationName']+=len(cad)==1
        parts=ref.split('|')
        choices=[]
        form='unresolved'
        if len(parts)==3 and parts[2]:
            form='id'
            choices=mats.get(('matid',parts[2]),[])
            C['wrongPipeSlotMatches']+=sum(bool(mats.get(('matid',v))) for v in parts[:2])
        elif len(parts)==2:
            form='name'
            choices=mats.get(('name',ref),[])
            C['partialMaterialNamesMatch']+=sum(bool(mats.get(('name',v))) for v in parts)
        if len(choices)!=1:
            C['nonuniqueMaterialAssignment']+=1
            cases.append([r[2],form,len(choices),len(cad)])
            continue
        C['resolvedBy'+form.capitalize()]+=1
        target_number=choices[0]
        target=rows[target_number]
        a0=r[5]['material'][1]
        a1=r[5]['material'][2]
        if form=='id':
            stored=raw[a0:a1].decode('utf-16le')
            prefix,separator,tail=stored.rpartition('|')
            if separator and tail==parts[2]:
                mid=a0+len((prefix+separator).encode('utf-16le'))
                verified[a0,mid].add('configurationMaterialReferencePrefixUnknown')
                verified[mid,a1].add('configurationMaterialId')
            else:
                verified[a0,a1].add('configurationMaterialReference.id')
            _,ta,tz=target[5]['matid']
            verified[ta,tz].add('referencedMaterialId')
        else:
            verified[a0,a1].add('configurationMaterialReference.name')
            _,ta,tz=target[5]['name']
            verified[ta,tz].add('referencedMaterialName')
        if len(cad)==1:
            _,ca,cz=r[5]['name']
            verified[ca,cz].add('configurationNameMatchingCAD')
        density=[]
        for k in node_children[target_number]:
            if rows[k][0]=='physicalproperties':
                density.extend(rows[i] for i in node_children[k] if rows[i][0]=='DENS')
        case=[r[2],form,1,len(cad),target[2]]
        if len(density)!=1 or 'value' not in density[0][5]:
            C['resolvedMaterialWithoutDensity']+=1
            cases.append(case)
            continue
        value,pa,pz=density[0][5]['value']
        try:
            number=float(value)
        except ValueError:
            number=math.nan
        if not math.isfinite(number) or number<=0 or len(cad)!=1 or cad[0][0] not in native:
            C['densityWithoutTypedCADWitness']+=1
            cases.append(case+[pa,pz])
            continue
        cfg,active=cad[0]
        stream,pos,rho,controls=native[cfg]
        check=close(number,rho)
        shifted=sum(close(number,k) for k in controls)
        C['densityComparisons']+=1
        C['densityMatches']+=check
        C['shiftedBinaryDensityMatches']+=shifted
        C['densityComparisonsActive']+=active
        C['densityMatchesActive']+=check and active
        C['densityMismatchBinary1000']+=not check and rho==1000
        others=[v[2] for k,v in native.items() if k!=cfg]
        C['densityAlternateConfigurationChecks']+=len(others)
        C['densityAlternateConfigurationMatches']+=sum(close(number,k) for k in others)
        if check:
            verified[pa,pz].add('densityTextKgPerCubicMetre')
            verified_density.add((pa,pz))
        case.extend([pa,pz,stream,pos,cfg,active,check,shifted,len(others),sum(close(number,k) for k in others)])
        cases.append(case)
    C['distinctDensityAttributesVerified']+=len(verified_density)
    assert all(len(x)==1 for x in verified.values())
    return cases, curves, {k:next(iter(v))for k,v in verified.items()}


def main(root,maps,out):
    versions=defaultdict(Counter)
    seen=set()
    records=[]
    rejects=[]
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        C=versions[c]
        for s in f['streams']:
            if s['type'].upper()!='MATERIALTREE':
                continue
            i,b=s['id'],s['data']
            C['streams']+=1
            C['examinedBytes']+=len(b)
            if not b:
                C['emptyStreams']+=1
                continue
            try:
                xml,spans=read_xml(b)
            except expat.ExpatError as e:
                rejects.append([d,i,c,len(b),'XML parse error',e.lineno,e.offset])
                continue
            except (UnicodeError,ValueError) as e:
                rejects.append([d,i,c,len(b),'UTF-16LE or lexical guard',str(e)])
                continue
            C['parsedMaterialTrees']+=1
            C['parsedBytes']+=len(b)
            C['xmlElements']+=len(xml)
            C['xmlAttributePairs']+=sum(len(r[5]) for r in xml)
            for sft in (2,4):
                try:read_xml(b[sft:])
                except (ValueError,UnicodeError,expat.ExpatError):pass
                else:C['shiftedStartPasses']+=1
            cases,curves,known=material_check(xml,b,f,C)
            cuts=defaultdict(list)
            for (a,z),label in sorted(known.items()):
                cuts[a].append((z,label))
            refined=[]
            for a,z,kind in spans:
                p=a
                for q,label in cuts.pop(p,[]):
                    refined.append((p,q,'materialTree.'+label))
                    p=q
                for q,label in cuts.pop(p,[]):
                    refined.append((p,q,'materialTree.'+label))
                    p=q
                assert p<=z
                if p<z:
                    refined.append((p,z,'materialTree.'+kind))
            assert not cuts
            spans=refined
            records.append([d,i,c,len(b),len(xml),cases,curves,spans])
    counts=sum(versions.values(),Counter())
    for k in ('shiftedStartPasses','shiftedBinaryDensityMatches','wrongPipeSlotMatches','partialMaterialNamesMatch'):
        counts.setdefault(k,0)
    out.write_text(json.dumps(dict(totals=counts,bySaveCode=versions,rows=sorted(records),
                                   rejects=sorted(rejects)),sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
