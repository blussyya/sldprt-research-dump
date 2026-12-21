"""Replace only the comparator of the published direct ordinary plane reader."""
from pathlib import Path
import sys

p,comparison=map(Path,sys.argv[1:])
s=p.read_text()
k='const txt=v=>Array.isArray(v)?v.join(\'\'):v;'
assert s.count(k)==1
s=s.replace(k,k+'''
const mc=Buffer.alloc(8);
function dy(x){
 assert(Number.isFinite(x));
 mc.writeDoubleBE(x);const v=mc.readBigUInt64BE(),e=Number(v>>52n&2047n);
 const m=(v&((1n<<52n)-1n))+(e?(1n<<52n):0n);
 return [v>>63n?-m:m,e?e-1075:-1074];
}
function add([a,b],[c,d]){const k=Math.min(b,d);return [(a<<BigInt(b-k))+(c<<BigInt(d-k)),k];}
function minus(a,[c,d]){return add(a,[-c,d]);}
function product([a,b],[c,d]){return [a*c,b+d];}
function on(p,o,n){
 return p.map((v,i)=>product(minus(dy(v),dy(o[i])),dy(n[i]))).reduce(add,[0n,0])[0]===0n;
}
''')
s=s.replace("X,(g,M)=>states.push([g.id,[...M.values()]]));","X,(g,M)=>{if(g.header[4]===0)states.push([g.id,[...M.values()]]);});")
old="if(len>0&&w.length>=3)planes.push([f.values.node_id,w,plane.values.pvec,q.map(x=>x/len),q]);"
new="""if(len>0&&w.length>=3){
        const shell=N.get(f.values.shell??f.values.front_shell),region=N.get(shell?.values.region);
        const body=N.get(shell?.values.body??region?.values.body);
        planes.push([f.values.node_id,w,plane.values.pvec,q.map(x=>x/len),q,f.values.sense,plane.values.sense,body?.type===12?body.index:null]);
     }"""
assert s.count(old)==1
s=s.replace(old,new)
a=s.index('   const actual=')
z=s.index('\n }\n assert.equal(checked.size',a)
s=s[:a]+comparison.read_text()+s[z:]
print(s,end='')
