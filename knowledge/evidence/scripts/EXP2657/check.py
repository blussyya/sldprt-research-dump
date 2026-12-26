"""Compare standard application properties with verified saved-release codes."""
import base64,hashlib,json,re,struct,subprocess,sys,uuid,xml.etree.ElementTree as ET
from pathlib import Path

AP='{http://schemas.openxmlformats.org/officeDocument/2006/extended-properties}'
def text(r,name):
    nodes=r.findall(AP+name);assert len(nodes)<=1 and all(len(n)==0 for n in nodes)
    return nodes[0].text if nodes else None
def safe_application(t):
    if t is None:return {'present':False}
    m=re.fullmatch(r'(?:SOLIDWORKS|SolidWorks|Solidworks)(?:[ \t]+(?:Premium|Professional|Standard))?(?:[ \t]+(\d{4}|\d+(?:\.\d+){1,3}))?(?:[ \t]+SP[ \t]*(\d+(?:\.\d+)*))?',t.strip())
    return {'present':True,'recognized':bool(m),'release':m.group(1)if m else None,'sp':m.group(2)if m else None}
def app(b):
    assert b'<!doctype' not in b.lower() and b'<!entity' not in b.lower()
    r=ET.fromstring(b);assert r.tag==AP+'Properties'
    version=text(r,'AppVersion')
    return {'app':safe_application(text(r,'Application')),'version':version if version and re.fullmatch(r'\d+(\.\d+){0,4}',version)else None,'appVersionPresent':version is not None}
def prop(b,ident,guid):
    assert b[:2]==b'\xfe\xff' and len(b)>=48
    v=int.from_bytes(b[2:4],'little');count=struct.unpack_from('<I',b,24)[0];assert v in (0,1) and 1<=count<=2
    s=[]
    for j in range(count):
        at=28+20*j;fmtid=str(uuid.UUID(bytes_le=b[at:at+16]));off=struct.unpack_from('<I',b,at+16)[0]
        assert off>=28+20*count and off+8<=len(b) and off%4==0
        size,n=struct.unpack_from('<II',b,off);assert 8+8*n<=size<=len(b)-off
        rows=[struct.unpack_from('<II',b,off+8+8*k)for k in range(n)]
        assert len({k for k,a in rows})==n and len({a for k,a in rows})==n and all(8+8*n<=a<size and a%4==0 for k,a in rows)
        s.append((fmtid,off,size,rows))
    assert len({f for f,o,z,rows in s})==len(s)
    bounds=sorted((o,o+z)for f,o,z,rows in s)
    assert all(u<=v for (a,u),(v,z)in zip(bounds,bounds[1:]))
    r=[(o,z,rows)for fmtid,o,z,rows in s if fmtid==guid];assert len(r)==1
    o,z,rows=r[0];found=[a for k,a in rows if k==ident]
    if not found:return {'present':False,'fmtid':guid,'sectionAt':o,'sectionBytes':z,'propertyIds':[k for k,a in rows],'propertyCount':len(rows)}
    a=found[0];end=min([p for k,p in rows if p>a]+[z]);v=b[o+a:o+end]
    t,pad=struct.unpack_from('<HH',v);assert pad==0
    if ident==0x12 and t==30:
        n=struct.unpack_from('<I',v,4)[0];assert 8+n<=len(v) and v[8+n-1]==0
        return {'present':True,'type':t,'app':safe_application(v[8:8+n].rstrip(bytes([0])).decode('ascii',errors='replace'))}
    if ident==0x17 and t==3 and len(v)>=8:
        i=struct.unpack_from('<I',v,4)[0];return {'present':True,'type':t,'major':i>>16,'minor':i&65535}
    return {'present':True,'type':t,'recognized':False}

def result(input):
    d=json.loads(subprocess.run(['node','-e',EXTRACT],input=json.dumps(input).encode(),stdout=subprocess.PIPE,check=True).stdout)
    prior=input['prior']
    assert d['file']==prior['file'] and d['blob']==prior['blob'] and d['bytes']==prior['bytes'] and d['container']==prior['container']
    version=prior['version']
    expected={4700:19,15000:30}[version]
    streams={name:[i,n,h,base64.b64decode(data)]for name,i,n,h,data in d['streams']}
    assert set(streams)==({'docProps/app.xml'}if d['container']=='modern'else {'\x05SummaryInformation','\x05DocumentSummaryInformation'})
    proof=dict(file=d['file'],blob=d['blob'],bytes=d['bytes'],container=d['container'],savedReleaseCode=version,expectedApplicationRevisionMajor=expected,streams={k:v[:3]for k,v in sorted(streams.items())})
    if d['container']=='modern':
        b=streams['docProps/app.xml'][3]
        v=app(b);assert v['appVersionPresent'] and v['version'] is not None
        proof.update(appXML=v,applicationMajorMatchesSavedRevision=int(v['version'].split('.')[0])==expected)
    else:
        proof.update(summary=prop(streams['\x05SummaryInformation'][3],0x12,'f29f85e0-4ff9-1068-ab91-08002b27b3d9'),documentSummary=prop(streams['\x05DocumentSummaryInformation'][3],0x17,'d5cdd502-2e9c-101b-9397-08002b2cf9ae'))
    return proof

def main():
    D=Path(sys.argv[1]).resolve();R=Path(sys.argv[2]).resolve();P=Path(__file__).resolve().parent
    global EXTRACT
    EXTRACT=(P/'extract_metadata.cjs').read_text()
    raw=(P.parent/'EXP2655/fixtures.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='538f777700a2a4711c6ce884237395499a5ac78f121e25306b1e6c0d2d353a63'
    manifest=json.loads(raw)
    raw=(P.parent/'EXP2655/proof.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='20e254f7f5289e115b4a6d55d784dcb58af67ef9c887cb7fb8e7ab61d675f8e9'
    prior={r['path']:r['proof']for r in json.loads(raw)}
    assert set(prior)=={r['path']for r in manifest}
    reader={}
    for name,blob in [('modern','dc1256f9f997340dcbe1302a3a05351cbe11f585'),('ole','7acebecf16f2437f4d964bf738f8bbbdd12f77b1')]:
        raw=(R/'src/container'/f'{name}.js').read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob
        reader[name]=raw.decode('utf-8')
    out=[]
    for f in manifest:
        raw=(D/f['path']).read_bytes()
        assert len(raw)==f['bytes']and hashlib.sha256(raw).hexdigest()==f['sha256']
        p=result(dict(fixture=dict(f,b64=base64.b64encode(raw).decode()),prior=prior[f['path']],reader=reader))
        line=json.dumps(p,sort_keys=True,separators=(',',':')).encode()+b'\n'
        out.append(dict(path=f['path'],proofSHA256=hashlib.sha256(line).hexdigest(),proof=p))
    print(json.dumps(out,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
