from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
k='         codes.push({surface:b.index,data:d.index,name,offset:m.start,marker,status,relation,bound,order,periodic:a.periodic,closed});'
assert s.count(k)==1
s=s.replace(k,k+'''
         if(marker==='D'){
           const cert={guard:false}, other=axes[1-i];
           const endq=j?a.nk-1:0;
           const kEnd=a.K.v[endq];
           const fixed=j?a.nc-1:0;
           const declared=(bound&&a.M.v[endq]===a.p+1&&kEnd===(j?hi:lo)&&!a.periodic);
           if(declared){
             const countV=axes[1].nc;
             assert(V.v.length===axes[0].nc*countV*dim);
             const rows=Array.from({length:other.nc},(_,j)=>{
               const at=(i===0?fixed*countV+j:j*countV+fixed)*dim;
               return V.v.slice(at,at+dim);
             });
             const knots=other.K.v.slice(0,other.nk).flatMap((v,k)=>Array(other.M.v[k]).fill(v));
             Object.assign(cert,{guard:true,rat,dim,rows,knots,p:other.p,periodicVarying:other.periodic});
           }
           codes.at(-1).boundary=cert;
         }
''')
print(s,end='')
