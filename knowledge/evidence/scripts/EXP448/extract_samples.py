"""Extract standalone sample parts and their neutral references without restoring archive paths."""
from ctypes import *
from pathlib import Path
import hashlib
import os
import re
import sys

lib=CDLL('libarchive.so.13')
def fn(name,ret,*args):
    f=getattr(lib,name)
    f.restype=ret
    f.argtypes=args
    return f
P=c_void_p
new=fn('archive_read_new',P)
support_rar=fn('archive_read_support_format_rar',c_int,P)
support_rar5=fn('archive_read_support_format_rar5',c_int,P)
op=fn('archive_read_open_filename',c_int,P,c_char_p,c_size_t)
next_header=fn('archive_read_next_header',c_int,P,POINTER(P))
pathname=fn('archive_entry_pathname',c_char_p,P)
size=fn('archive_entry_size',c_longlong,P)
kind=fn('archive_entry_filetype',c_uint,P)
read=fn('archive_read_data',c_ssize_t,P,P,c_size_t)
skip=fn('archive_read_data_skip',c_int,P)
free=fn('archive_read_free',c_int,P)
err=fn('archive_error_string',c_char_p,P)

root=Path(sys.argv[1]).resolve()
archive=root/'archive.rar'
pin='43d1616b12216e755d777e8ccf88c852f585df62fc9d80d7e3a01427a59eca6f'
with archive.open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()==pin
    assert f.seek(0,os.SEEK_END)==686872588
a=new()
assert a
for mode in (support_rar,support_rar5):mode(a)
if op(a,os.fsencode(archive),65536)!=0:
    raise OSError(err(a))
for d in ('parts','step'):
    (root/d).mkdir(exist_ok=True)
buffer=create_string_buffer(65536)
headers={}
seen=set()
total=0
def save(dst,expected):
    global total
    assert dst not in seen and 0<expected<=20_000_000
    seen.add(dst)
    total+=expected
    assert total<=2_000_000_000
    dg=hashlib.sha256()
    received=0
    with dst.open('xb') as f:
        while received<expected:
            n=read(a,buffer,len(buffer))
            if n<1:raise OSError((str(dst), n, err(a)))
            chunk=buffer.raw[:n]
            dg.update(chunk)
            f.write(chunk)
            received+=n
        assert received==expected
    print(dst.parent.name,dst.name,received,dg.hexdigest(),sep='\t')
try:
    while True:
        entry=P()
        code=next_header(a,byref(entry))
        if code==1:
            break
        if code!=0:raise OSError((code,err(a)))
        name=os.fsdecode(pathname(entry)).replace('\\','/')
        leaf=name.rsplit('/',1)[-1]
        if match:=re.fullmatch(r'([0-9A-Za-z_-]{1,80})\.(SLDPRT|STEP|STP)',leaf,re.IGNORECASE):
            mode='parts' if match[2].lower()=='sldprt' else 'step'
            if kind(entry)==0x8000:
                suffix='.sldprt' if mode=='parts' else '.step'
                save(root/mode/(match[1]+suffix),size(entry))
        else:
            suffix=leaf.rsplit('.',1)[-1].lower() if '.' in leaf else ''
            headers[suffix]=headers.get(suffix,0)+1
            if skip(a)!=0:raise OSError((name,err(a)))
finally:
    free(a)
    print(len(seen),total,headers,file=sys.stderr)
