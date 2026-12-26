"""Compare save-environment records and ordinary document timestamps on cube controls."""
import base64,datetime,hashlib,json,struct,subprocess,sys
from pathlib import Path
from collections import Counter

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
def utc(t):
    return int(datetime.datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())if t else None
def history(b,pinned):
    r=Read(b);r.literal('moVersionHistory_c');n=r.u32();assert n<=1000
    rows=[]
    for i in range(n):
        r.u32();r.u16();t=r.u32();r.string();v=r.u32()
        if i==0:r.literal('moDateCodeHistory_c')
        else:r.tag(0x8003)
        k=r.u32();assert k<=100
        d=r.words(k);day=(d[-1]&0xffffff)if d else 0
        rows.append([v,day or None,bool(d and d[0]>>24==1),t or None])
    expected=[[v,d,c,utc(t)]for v,d,c,t in pinned]
    assert rows==expected,('History cross-reader mismatch',len(rows),len(expected))
    assert len(b)-r.p in(0,22),('History footer',len(b)-r.p)
    return rows,r.p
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
def header2(b,code):
    r=Read(b);r.literal('moHeader_c')
    if code>=15000:assert r.u32()==1
    r.literal('su_CStringArray',0)
    for _ in range(r.count()):r.string()
    r.tag(0x8003)
    for _ in range(r.count()):r.string()
    r.literal('suObList');count=r.count();out=[]
    for i in range(count):
        if i==0:r.literal('moLogs_c')
        else:r.tag(0x8008)
        for j in range(r.count()):
            if i==j==0:r.literal('moStamp_c')
            else:r.tag(0x800a)
            at=r.p;event=r.u16();r.u16();r.u16();sec=r.u32();t=r.string(True)
            assert event in(0,1,2)and t in [(('Created','Modified','Deleted')[event]).encode('utf-16le'),(('Created','Modified','Deleted')[event]).encode('ascii')],('event',at,event)
            assert 315532800<=sec<=2082758400,('event seconds',at)
            out.append([at,event,sec])
        r.u32();r.string()
    end=r.p
    # The next class is a documented right fence; no external string is read.
    r.take(8)
    marker=struct.pack('<HHH',65535,1,len('moExtObjectList_c'))+b'moExtObjectList_c'
    if b.startswith(marker,r.p):r.literal('moExtObjectList_c');assert 0<r.count()<4
    else:r.take(6)
    r.literal('moExtObject_c')
    return out,count,end,r.p
def filetime(a,b):
    return ((b<<32)|a)//10000000-11644473600
def result(input):
    d=json.loads(subprocess.run(['node','-e',EXTRACT],input=json.dumps(input).encode(),stdout=subprocess.PIPE,check=True).stdout)
    streams={name:[i,n,h,base64.b64decode(data)]for name,i,n,h,data in d['streams']}
    assert 'History'in streams and 'Biography'in streams,('missing required metadata',d['file'][:8])
    h,end=history(streams['History'][3],d['history'])
    B=biography(streams['Biography'][3])
    logs=[];log_count=0;header_end=None;header_status='absent'
    if 'Header2'in streams:
        try:logs,log_count,log_end,header_end=header2(streams['Header2'][3],d['version']);header_status='checked'
        except (AssertionError,IndexError,struct.error)as e:header_status='refused';header_end=None
    history_seconds={t for v,day,created,t in h if t}
    event_seconds={s for at,event,s in logs}
    C=Counter();D=Counter();E=Counter();rows=[];history_used=set()
    for i,(a,w,ss,z)in enumerate(B):
        C['biographyRows']+=1
        exact=[j for j,(v,day,created,t)in enumerate(h)if(w[0],w[1])==(v,day)]
        masked=[j for j,(v,day,created,t)in enumerate(h)if(w[0],w[1]&0xffffff)==(v,day)]
        C['exactReleaseDay']+=bool(exact);C['maskedReleaseDay']+=bool(masked);history_used.update(masked)
        for k in range(1,8):
            D['releaseDayShift'+str(k)]+=any((w[k],w[k+1]&0xffffff)==(v,day)for v,day,created,t in h)
        for k,q in enumerate(w):
            E['recordWordHistory'+str(k)]+=q in history_seconds
            E['recordWordLog'+str(k)]+=q in event_seconds
        sr=[]
        for j,(p,W,e)in enumerate(ss):
            C['snapshots']+=1
            normal=filetime(W[0],W[1]);rev=filetime(W[1],W[0]);adj=filetime(W[1],W[2]);adjrev=filetime(W[2],W[1])
            res=[]
            for k,sec in [('lowHigh',normal),('highLow',rev),('shiftLowHigh',adj),('shiftHighLow',adjrev)]:
                plausible=315532800<=sec<=2082758400
                C[k+'Plausible']+=plausible
                hm=[t for t,v in enumerate(h)if v[3]==sec and sec]
                lm=Counter(event for at,event,s in logs if s==sec)
                C[k+'HistoryMatch']+=bool(hm);C[k+'LogMatch']+=bool(lm)
                if k=='lowHigh':
                    raw=(W[1]<<32)|W[0]
                    C['wholeSecondLowHigh']+=raw%10000000==0
                res.append([k,plausible,hm,dict(lm)])
            sr.append([p,e,res])
        C['sameSnapshotClock']+=ss[0][1][:2]==ss[1][1][:2]
        C['firstClockBeforeSecond']+=filetime(ss[0][1][0],ss[0][1][1])<filetime(ss[1][1][0],ss[1][1][1])
        rows.append([a,z,exact,masked,sr])
    C['historyRows']=len(h);C['historyRowsWitnessed']=len(history_used);C['headerLogRows']=log_count;C['headerStampRows']=len(logs)
    return dict(file=d['file'],blob=d['blob'],bytes=d['bytes'],version=d['version'],container=d['container'],streams={k:v[:3]for k,v in sorted(streams.items())},historyEnd=end,headerStatus=header_status,headerEnd=header_end,counts=C,shiftedReleaseDay=D,recordWordTimeMatches=E,rows=rows)

def main():
    D=Path(sys.argv[1]).resolve();R=Path(sys.argv[2]).resolve();P=Path(__file__).resolve().parent
    global EXTRACT
    EXTRACT=(P/'extract_metadata.cjs').read_text()
    raw=(P/'fixtures.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='538f777700a2a4711c6ce884237395499a5ac78f121e25306b1e6c0d2d353a63'
    manifest=json.loads(raw)
    reader={}
    for name,blob in [('modern','dc1256f9f997340dcbe1302a3a05351cbe11f585'),('ole','7acebecf16f2437f4d964bf738f8bbbdd12f77b1'),('history','8aae49e050634a4f43005dba37b25e933782a5f3')]:
        raw=(R/'src/container'/f'{name}.js').read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob
        reader[name]=raw.decode('utf-8')
    out=[]
    for f in manifest:
        raw=(D/f['path']).read_bytes()
        assert len(raw)==f['bytes']and hashlib.sha256(raw).hexdigest()==f['sha256']
        p=result(dict(fixture=dict(f,b64=base64.b64encode(raw).decode()),reader=reader))
        line=json.dumps(p,sort_keys=True,separators=(',',':')).encode()+b'\n'
        out.append(dict(path=f['path'],proofSHA256=hashlib.sha256(line).hexdigest(),proof=p))
    print(json.dumps(out,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
