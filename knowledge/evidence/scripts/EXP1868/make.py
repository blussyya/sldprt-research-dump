from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
where=Path(__file__).parent
out=StringIO()
with redirect_stdout(out):runpy.run_path(str(where/'base.py'),run_name='__main__')
s=out.getvalue()
s=s.replace("const wanted=new Map(JSON.parse(fs.readFileSync(CHECK)).rows.filter(q=>q.group==='net').map(q=>[q.h,q]));","const wanted=new Map(JSON.parse(fs.readFileSync(CHECK)).map(q=>[q.sha256,q]));\nconst fixtures=[];")
start=s.index(' const cfg=q.sel?.selected;')
finish=s.index('\n}\nassert.equal(wanted.size',start)
arch=(where/'archive.inc').read_text()
arch=arch[:arch.index('\n const o=M.isOLE2')]
arch=arch.replace('if(ordinary.length>1)', 'if(ordinary.length>1)').replace("   for(let i=1;i<res.out.length;i++){", "   add(Buffer.from(res.out[0].body),'Primary',stream,0);\n   for(let i=1;i<res.out.length;i++){")
prefix=r"""
 const A=L.archive(raw);
 const ids=L.select(A);
 const cfg=ids.matching.length===1&&ids.ids.includes(ids.matching[0])?ids.matching[0]:null;
 const inventory=A.names.reduce((a,n)=>{if(/^(?:Contents\/)?Config-(\d+)-FeatureBodies\/LocalBodies$/i.test(n))a.local++;if(/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.test(n))a.ordinary++;return a;},{local:0,ordinary:0});
 fixtures.push({h,code:A.code,cfg,why:cfg===null?'noUniqueExactHeader2Match':'exactHeader2Match',...inventory});
 q.code=A.code;
 if(cfg===null){bump(totals,'configRefused');continue;}
"""
s=s[:start]+prefix+arch+s[finish:]
s=s.replace('console.error(JSON.stringify(totals));','console.error(JSON.stringify({totals,fixtures:fixtures.sort((a,b)=>a.h.localeCompare(b.h))}));')
print(s,end='')
