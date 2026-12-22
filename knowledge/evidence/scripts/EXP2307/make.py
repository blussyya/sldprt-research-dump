from pathlib import Path
import sys
s=Path(sys.argv[1])
a=(s/'EXP1744/read-net.cjs').read_text();b=(s/'EXP2273/native.inc').read_text()
b=b[:b.index(' for(const id of')]
assert b.count(' /* RAW EVALUATOR INPUT */')==1
b=b.replace(' /* RAW EVALUATOR INPUT */',' '+(s/'EXP1790/extract.inc').read_text())
f=(s/'EXP2303/finish.inc').read_text()
n="      if(C.name==='SWEPT_SURF')r.carrier.children={section:topo(C,'section')};"
assert f.count(n)==1
f=f.replace(n,n+"""
      if(C.name==='SWEPT_SURF'&&selected.has(edge.index)){
         const old=selected.get(edge.index);assert(old.fin===fin.index&&old.face===f.index&&old.frame===q.digest);
         const sec=get(C,'section'),nc=get(sec,'nurbs'),dc=get(sec,'data');
         assert(sec?.name==='B_CURVE'&&sec.index===1812&&nc?.name==='NURBS_CURVE'&&dc?.name==='CURVE_DATA');
         const A=get(nc,'knots'),M=get(nc,'knot_mult'),Z=get(nc,'bspline_vertices');
         assert(A?.name==='KNOT_SET'&&M?.name==='KNOT_MULT'&&Z?.name==='BSPLINE_VERTICES');
         const as=wordSpan(A,'knots','f'),ms=wordSpan(M,'mult','n'),vs=wordSpan(Z,'vertices','f');
         assert(as.end-as.start===8*A.length&&ms.end-ms.start===2*M.length&&vs.end-vs.start===8*Z.length);
         function precision(n){
            const t=positions.get(n.index)?.get(n.name+'.tolerance');
            if(!t)return {state:'omitted'};
            assert(t.kind==='f'&&n.start<=t.start&&t.end<=n.end&&t.end-t.start===8);
            const bits=bytes.subarray(t.start,t.end).toString('hex');
            const val=bytes.readDoubleBE(t.start),isNull=bits==='c2bc928f996e0000';
            assert(Object.is(isNull?null:val,n.values.tolerance));
            return {id:n.index,span:[t.start,t.end],word:bits,state:isNull?'literalNull':Number.isFinite(val)&&val>0?'positive':'other'};
         }
         r.input.swept={section:sec.index,sectionSense:sense(sec),sectionNurbs:nc.index,
             direction:rawFloat(C,'sweep','v'),internalScale:rawFloat(C,'scale','f'),
             physicalCounts:[A.length,M.length,Z.length],
             data:{degree:literal(nc,'degree','n'),nVerts:literal(nc,'n_vertices','d'),nKnots:literal(nc,'n_knots','d'),
               dim:literal(nc,'vertex_dim','n'),periodic:literal(nc,'periodic','l'),rational:literal(nc,'rational','l'),
               mults:literal(M,'mult','n'),knots:rawFloat(A,'knots','f'),c:rawFloat(Z,'vertices','f')}};
         r.input.precision={edge:precision(edge),vertex:[precision(get(peer,'vertex')),precision(get(fin,'vertex'))]};
      }
""")
lead="const selected=new Map(JSON.parse(fs.readFileSync(CHECK)).selected.map(r=>[r.edge,r]));"
print(a[:a.index('function extract')]+lead+b+f,end='')
