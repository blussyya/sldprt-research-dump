import base64,collections,hashlib,json,lzma,struct,sys
from pathlib import Path
S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
sys.path.insert(0,str(S/'EXP191'))
from manager import manager,headers,string
sys.path.insert(0,str(S/'EXP1166'))
from check_cmgr_alias_and_clock import PREFIXES
sys.path.insert(0,str(S/'EXP210'))
from header_logs import read as read_header,declare
d=json.loads(Path(sys.argv[3]).read_text())
W={(h,i):(c,z,n)for h,i,c,a,z,_,_,n,_ in d['rows']}if mode=='original' else {}
P=collections.defaultdict(list)
source=(S/'EXP1166'/f'{mode}-cmgr-clocks.json.xz').read_bytes()
assert hashlib.sha256(source).hexdigest()=={'original':'8b8131aacade1c9064477f229778f2c44435ef146d15ce3d17495e1332e3a9b2','net':'6dd14da6fd9eeb3822591fb8529596707839a658e1cfe6fc0988572784b8c269'}[mode]
for row in json.loads(lzma.decompress(source)):
    if row[8]is not None:P[row[0],row[1]].append(row)
C=collections.Counter()
rows=[]
values=set()
seen=set()
wide=bytes.fromhex('fffeff')
empty=wide+bytes(1)
for ln in sys.stdin:
    h,c,rr,Hjs=json.loads(ln)
    assert h[:8] not in seen;seen.add(h[:8])
    data={i:(n,base64.b64decode(v))for i,n,v in rr}
    by={name.rsplit('/',1)[-1]:(i,b)for i,(name,b)in data.items()}
    for i,(name,b)in data.items():
        if not name.endswith('CMgr'):continue
        if mode=='original' and (h,i)not in W:continue
        refs=P.get((h[:8],i),[])
        if not refs:continue
        if mode=='original':
            cc,z,n=W.pop((h,i));refs=[r for r in refs if r[8]==z]
            assert len(refs)==1 and cc==c and len(b)==n
        for r in refs:
            cid,order,p,t,z=r[3],r[4],r[6],r[7],r[8]
            assert z in (139,143,147,199) and b.startswith(bytes.fromhex('ffff01001400')+b'moConfigurationMgr_c')
            assert p+46==t and b[p:p+18] in PREFIXES
            assert b[t-4:t]==b'\xff'*4 and b[t+8:t+10]==bytes((2,0)) and b[z:z+8]==b[t:t+8]
            C['scope']+=1
            spans=[]
            q=z-50
            assert b[q:q+4]==empty and string(b,q)==(q+4,'')
            C['rightEmpty']+=1
            spans.append([q,q+4,'rightEmpty',None])
            C['shiftedEmpty']+=sum(b[q+s:q+s+4]==empty for s in(-4,-2,2,4))
            if z==147:
                q=44
                assert b[q:q+4]==empty and string(b,q)==(q+4,'')
                C['firstEmpty']+=1
                spans.append([q,q+4,'firstEmpty',None])
                C['shiftedEmpty']+=sum(b[q+s:q+s+4]==empty for s in(-4,-2,2,4))
            elif z==199:
                q=96
                assert b[q:q+4]==empty and string(b,q)==(q+4,'')
                C['middleEmpty']+=1
                spans.append([q,q+4,'middleEmpty',None])
                C['shiftedEmpty']+=sum(b[q+s:q+s+4]==empty for s in(-4,-2,2,4))
                q=44
                assert b[q:q+3]==wide
                end,txt=string(b,q)
                assert len(txt)==16 and end==80 and txt.isprintable()
                hid,hb=by['Header2']
                _,_,logs,fields=read_header(hb,c)
                src=[]
                for a,k,role in fields:
                    if role in ('string','featureName','fileDefinitionString') and string(hb,a)[1]==txt:src.append([a,k,role])
                assert len(src)==1 and src[0][2]=='featureName'
                a,k,_=src[0]
                assert hb[a:k]==b[q:end]
                lm=[(j,word,len(stamps))for j,(word,name,stamps)in enumerate(logs)if name==txt]
                assert lm==[(5,5,1)]
                hm=headers(by['CMgrHdr2'][1],c)[0]
                assert txt not in {x[6]for x in hm}|{x[7]for x in hm}|{x[4]for x in manager(b)}
                db=by['Definition'][1];sig=declare('uoJournal_c',0)
                assert db.count(sig)==1 and string(db,db.index(sig)+len(sig))[1]!=txt
                C['logNameExact']+=1
                C['shiftedNameSource']+=sum(hb[a+s:k+s]==b[q:end]for s in(-4,-2,2,4))
                C['shiftedNameTarget']+=sum(b[q+s:end+s]==hb[a:k]for s in(-4,-2,2,4))
                values.add(b[q:end])
                spans.append([q,end,'logNameCopy',[hid,a,k,5,hashlib.sha256(hb).hexdigest()]])
            rows.append([h,i,c,z,hashlib.sha256(b).hexdigest(),sorted(spans)])
assert not W
C['distinctNonemptyStrings']=len(values)
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
