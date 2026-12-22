from ctypes import *
from pathlib import Path
from hashlib import sha256
import sys
a=CDLL('libarchive.so.13')
def setup(name,ret,*args):
 f=getattr(a,name);f.restype=ret;f.argtypes=list(args);return f
new=setup('archive_read_new',c_void_p);p=new()
for k in ('archive_read_support_filter_all','archive_read_support_format_all'):setup(k,c_int,c_void_p)(p)
assert setup('archive_read_open_filename',c_int,c_void_p,c_char_p,c_size_t)(p,sys.argv[1].encode(),10240)==0
next_=setup('archive_read_next_header',c_int,c_void_p,POINTER(c_void_p))
name=setup('archive_entry_pathname',c_char_p,c_void_p)
read=setup('archive_read_data',c_ssize_t,c_void_p,c_void_p,c_size_t)
skip=setup('archive_read_data_skip',c_int,c_void_p)
w={'1b958867e22bf9864f091ff0445e135f15f1d79747aabcef8189f8508deaeb99','68bb5620567eb0bc43b2171f7e1a07cb4eaab09e989b97bc3c7c25e362d7a4ff'}
d=Path(sys.argv[2]);d.mkdir(exist_ok=True)
e=c_void_p();b=create_string_buffer(1048576)
while w and next_(p,byref(e))==0:
 if not name(e).lower().endswith(b'.sldprt'):
  skip(p);continue
 buf=bytearray()
 while (n:=read(p,b,len(b)))>0:buf+=b.raw[:n]
 if n<0:continue
 h=sha256(buf).hexdigest()
 if h in w:
  (d/(h+'.sldprt')).write_bytes(buf);w.remove(h);print(h,flush=True)
assert not w,w
