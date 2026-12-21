from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
where=Path(__file__).parent
out=StringIO()
with redirect_stdout(out):runpy.run_path(str(where/'base.py'),run_name='__main__')
s=out.getvalue().replace('inflate:z.inflateSync,inflateRaw:z.inflateRawSync','inflate:input=>{const q=z.inflateSync(input,{info:true,maxOutputLength:128*1024*1024});assert.equal(q.engine.bytesWritten,input.length);return q.buffer;},inflateRaw:z.inflateRawSync')
s=s.replace('const P=require',"const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');\nconst P=require")
a=s.index(' const name=A.names.find')
b=s.index('\n}\nassert.equal(wanted.size',a)
assert a<b
print(s[:a]+(where/'archive.inc').read_text()+s[b:],end='')
