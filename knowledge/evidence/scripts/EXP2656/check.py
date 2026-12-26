"""Compare Biography clocks with typed document-level XML times on cube controls."""
import base64,datetime,hashlib,json,re,struct,subprocess,sys,xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

class Read:
    def __init__(self,b):self.b=b;self.p=0
    def take(self,n):
        assert 0<=n<=len(self.b)-self.p,('truncated',self.p,n)
        a=self.p;self.p+=n;return self.b[a:self.p]
    def u8(self):return self.take(1)[0]
    def u16(self):return int.from_bytes(self.take(2),'little')
    def u32(self):return int.from_bytes(self.take(4),'little')
    def words(self,n):return [self.u32()for _ in range(n)]
    def literal(self,name,schema=1):
        assert self.take(6+len(name))==struct.pack('<HHH',65535,schema,len(name))+name.encode('ascii'),('literal',self.p,name)
    def tag(self,n):assert self.u16()==n,('tag',self.p,n)
    def count(self):
        n=self.u16()
        if n==65535:n=self.u32()
        assert n<=len(self.b),('count',self.p,n)
        return n
    def string(self,return_bytes=False):
        a=self.p;n=self.u8()
        if n==255:
            assert self.take(2)==bytes.fromhex('feff'),('CString marker',a)
            n=self.u8();assert n<255,('extended CString',a);v=self.take(n*2)
        else:v=self.take(n)
        return v if return_bytes else (a,self.p)
def biography(b):
    r=Read(b);r.literal('moBiography_c');n=r.u32();assert n<=1000
    rows=[]
    for i in range(n):
        a=r.p;words=r.words(9);r.string();r.u16();snapshots=[]
        for j in range(2):
            start=r.p;w=r.words(3)
            for _ in range(6):r.string();r.words(3)
            snapshots.append([start,w,r.p])
        rows.append([a,words,snapshots,r.p])
    assert r.p==len(b),('Biography remainder',len(b)-r.p)
    return rows
CORE='{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}coreProperties'
DC='{http://purl.org/dc/terms/}'
EPOCH=datetime.datetime(1601,1,1,tzinfo=datetime.timezone.utc)
TIME=re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,7}))?(Z|[+-]\d{2}:\d{2})')
def ticks(t):
    m=TIME.fullmatch(t);assert m is not None,'unsupported XML datetime'
    a,f,offset=m.groups();dt=datetime.datetime.fromisoformat(a+('+00:00'if offset=='Z'else offset))
    s=dt-EPOCH;v=(s.days*86400+s.seconds)*10000000+int((f or '').ljust(7,'0'))
    assert v>0;return v
def coretimes(b):
    # Read only the typed time elements; never emit the other XML contents.
    assert b'<!doctype'not in b.lower()and b'<!entity'not in b.lower()
    root=ET.fromstring(b);assert root.tag==CORE
    T={}
    for k in ('created','modified'):
        rows=root.findall(DC+k)
        assert all(len(r)==0 and r.text for r in rows)
        T[k]=sorted(ticks(r.text)for r in rows)
    return T
def result(input):
    d=json.loads(subprocess.run(['node','-e',EXTRACT],input=json.dumps(input).encode(),stdout=subprocess.PIPE,check=True).stdout)
    streams={name:[i,n,h,base64.b64decode(data)]for name,i,n,h,data in d['streams']}
    prior=input['prior']
    assert d['file']==prior['file']and d['blob']==prior['blob']and d['bytes']==prior['bytes']and d['container']==prior['container']
    assert streams['Biography'][:3]==prior['streams']['Biography']
    B=biography(streams['Biography'][3])
    assert len(B)==len(prior['rows'])
    for b,p in zip(B,prior['rows']):
        assert b[0]==p[0]and b[3]==p[1]and [(a,e)for a,W,e in b[2]]==[(a,e)for a,e,_ in p[4]]
    C=Counter();rows=[];D=dict(file=d['file'],container=d['container'],version=prior['version'],streams={k:v[:3]for k,v in sorted(streams.items())})
    if 'coreXML'not in streams:
        return dict(D,coreStatus='absent',counts=dict(biographyRows=len(B),biographySnapshots=len(B)*2))
    T=coretimes(streams['coreXML'][3]);counts={k:len(v)for k,v in T.items()};C['biographyRows']=len(B);C['biographySnapshots']=len(B)*2
    C['createdElements']=counts['created'];C['modifiedElements']=counts['modified']
    C['hasCreated']=bool(T['created']);C['hasModified']=bool(T['modified'])
    C['modifiedSameAsCreated']=bool(T['created']and T['modified']and T['created'][-1]==T['modified'][-1])
    C['modifiedEarlierThanCreated']=bool(T['created']and T['modified']and T['modified'][-1]<T['created'][-1])
    def matches(q,k):
        V=T[k]
        if not V:return [False,False,False,False]
        return [q==V[-1],q//10000000==V[-1]//10000000,q in V,q//10000000 in {x//10000000 for x in V}]
    for i,(a,w,ss,z)in enumerate(B):
        for j,(p,W,e)in enumerate(ss):
            cand=[('lowHigh',(W[1]<<32)|W[0]),('highLow',(W[0]<<32)|W[1]),('shiftLowHigh',(W[2]<<32)|W[1]),('shiftHighLow',(W[1]<<32)|W[2])]
            comparisons=[]
            for label,q in cand:
                vals={k:matches(q,k)for k in T}
                for k,v in vals.items():
                    for mode,m in zip(('LatestTicks','LatestSecond','AnyTicks','AnySecond'),v):C[label+k+mode]+=m
                comparisons.append([label,vals])
            rows.append([i,j,p,e,comparisons])
    if T['modified']:
        last=B[-1][2][-1][1];q=(last[1]<<32)|last[0]
        C['finalSnapshotModifiedLatestTicks']=q==T['modified'][-1]
        C['finalSnapshotModifiedLatestSecond']=q//10000000==T['modified'][-1]//10000000
        # A signed difference is enough to show a refusal without reporting either timestamp.
        D['finalSnapshotMinusLatestModifiedSecond']=q//10000000-T['modified'][-1]//10000000
    return dict(D,coreStatus='checked',counts=C,rows=rows)

def main():
    D=Path(sys.argv[1]).resolve();R=Path(sys.argv[2]).resolve();P=Path(__file__).resolve().parent
    global EXTRACT
    EXTRACT=(P/'extract_metadata.cjs').read_text()
    raw=(P.parent/'EXP2655/fixtures.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='538f777700a2a4711c6ce884237395499a5ac78f121e25306b1e6c0d2d353a63'
    manifest=json.loads(raw)
    raw=(P.parent/'EXP2655/proof.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='20e254f7f5289e115b4a6d55d784dcb58af67ef9c887cb7fb8e7ab61d675f8e9'
    previous={r['path']:r['proof']for r in json.loads(raw)}
    assert set(previous)=={r['path']for r in manifest}
    reader={}
    for name,blob in [('modern','dc1256f9f997340dcbe1302a3a05351cbe11f585'),('ole','7acebecf16f2437f4d964bf738f8bbbdd12f77b1')]:
        raw=(R/'src/container'/f'{name}.js').read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob
        reader[name]=raw.decode('utf-8')
    out=[]
    for f in manifest:
        raw=(D/f['path']).read_bytes()
        assert len(raw)==f['bytes']and hashlib.sha256(raw).hexdigest()==f['sha256']
        p=result(dict(fixture=dict(f,b64=base64.b64encode(raw).decode()),prior=previous[f['path']],reader=reader))
        line=json.dumps(p,sort_keys=True,separators=(',',':')).encode()+b'\n'
        out.append(dict(path=f['path'],proofSHA256=hashlib.sha256(line).hexdigest(),proof=p))
    print(json.dumps(out,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
