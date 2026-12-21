import base64,inspect,json,lzma,struct,sys
from hashlib import sha256
from pathlib import Path
s=Path(sys.argv[1]);sys.path.insert(0,str(s/'EXP210'))
from header_logs import read as logs
import manager as M
features={r['h']:r for r in json.load(lzma.open(s/'EXP1619/net.json.xz'))['rows']}
earlier={r['h']:r for r in json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']}
text=inspect.getsource(M.headers).replace('def headers(b, code):','def variant(b, code, width, footer):')
text='\n'.join(line for line in text.splitlines() if not line.strip().startswith(('width =','footer =','else (8, 12)')))
env=vars(M).copy();exec(text,env)
def read(q,k):
    return base64.b64decode(q[k]) if q.get(k) is not None else None
def error(fn):
    try:return fn(),None
    except (AssertionError,ValueError,IndexError,TypeError,struct.error) as e:
        t=e.__traceback__
        while t.tb_next:t=t.tb_next
        import linecache
        return None,[type(e).__name__,linecache.getline(t.tb_frame.f_code.co_filename,t.tb_lineno).strip()]
out=[]
for line in sys.stdin:
    q=json.loads(line); h=q['h']; b=read(q,'CMgrHdr2'); m=read(q,'CMgr'); head=read(q,'Header2'); ms=read(q,'ModelStamps'); c=q['c']
    old,oe=error(lambda:M.headers(b,c))
    mgr,me=error(lambda:M.manager(m))
    copies=[i for i,x in q['models'] if head and base64.b64decode(x)==head]
    d=features[h]; assert d['code']==c and d['ids']==q['nativeIds']
    assert q['directory']=={'CMgrHdr2':1,'CMgr':1,'Header2':1,'ModelStamps':1,'Features':0}
    log_result,log_error=error(lambda:logs(head,c))
    if log_result:
        end=log_result[0]; outer=struct.unpack_from('<3I',ms)
        positions=[i for i in range(end,min(len(head)-15,end+512))
                   if struct.unpack_from('<I',head,i)[0]==outer[2] and struct.unpack_from('<I',head,i+12)[0]==outer[0]]
    else:
        positions=[]
    tried=[]
    for width in (0,4,8,12,16):
        for footer in (0,4,8,12,16):
            v,_=error(lambda:env['variant'](b,c,width,(footer,)))
            if v:
                rows,end=v
                tried.append(dict(width=width,footer=footer,flags=[r[4] for r in rows if r[3]],
                   rowIds=[r[4] for r in rows], stampIds=[r[4] for r in rows if ms and len(ms)==12 and r[5]==struct.unpack_from('<I',ms,4)[0]],
                   stampShiftMatches=[d0 for r in rows for d0 in (-4,-2,2,4)
                       if 0<=(p:=M.string(b,r[0]+4)[0]+4+d0)<=len(b)-4
                       and struct.unpack_from('<I',b,p)[0]==struct.unpack_from('<I',ms,4)[0]],
                   namedRoster=bool(mgr) and len(mgr)==len(rows) and {(r[4],r[6]) for r in rows}=={(r[3],r[4]) for r in mgr}))
    out.append(dict(h=h,code=c,lengths={k:len(v) if v is not None else None for k,v in [('CMgrHdr2',b),('CMgr',m),('Header2',head),('ModelStamps',ms)]},
        directory=q["directory"],headerLogParsed=log_result is not None,headerOuterPairLocations=positions,headerError=oe,managerError=me,variant=tried,managerIds=[r[3] for r in mgr or []],copies=copies,
        features={k:d.get(k) for k in ('xml','typedModels','ids')}, prior=earlier[h]['sel']))
assert len(out)==10
print(json.dumps(sorted(out,key=lambda r:r['h']),separators=(',',':'),sort_keys=True))
