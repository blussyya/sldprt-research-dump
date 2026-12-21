from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
k='   rows.push({surface:b.index'
assert s.count(k)==1
s=s.replace(k,'''   function reals(x,k){
     const s=span(x,k);assert(s&&s.start>=x.start&&s.end<=x.end&&(s.end-s.start)%8===0);
     return Array.from({length:(s.end-s.start)/8},(_,i)=>xt.readDoubleBE(s.start+8*i));
   }
   const trims=axes[0].periodic?[153,80].map(id=>{
      const f=N.get(id), e=N.get(f.values.edge), peer=N.get(f.values.other);
      assert(e.name==='EDGE'&&peer.values.other===id&&peer.values.edge===e.index);
      return [f,peer].map(q=>{
        const l=N.get(q.values.loop),face=N.get(l.values.face), ownSurf=N.get(face.values.surface),v=N.get(q.values.vertex),a=N.get(v.values.point);
        const t=N.get(q.values.curve),bs=N.get(t?.values.basis_curve);
        assert(face.name==='FACE'&&ownSurf.name&&a?.name==='POINT');
        assert(t?.name==='TRIMMED_CURVE'&&bs?.name==='SP_CURVE'&&bs.values.surface===ownSurf.index);
        assert(t.values.owner===q.index&&q.values.edge===e.index);
        const uv=N.get(bs.values.b_curve), nc=N.get(uv.values.nurbs);
        assert(uv.name==='B_CURVE'&&nc.name==='NURBS_CURVE');
        const A=array(nc,'bspline_vertices','BSPLINE_VERTICES','vertices','f'),
          K=array(nc,'knots','KNOT_SET','knots','f'),M=array(nc,'knot_mult','KNOT_MULT','mult','n');
        assert(A&&M&&K);
        const uvCurve={p:scalar(nc,'degree','n'),dim:scalar(nc,'vertex_dim','n'),n:scalar(nc,'n_vertices','d'),
          rational:scalar(nc,'rational','l'),periodic:scalar(nc,'periodic','l'),c:A.v,
          knots:K.v,mult:M.v,nk:scalar(nc,'n_knots','d')};
        const model=ownSurf.name==='PLANE'?['pvec','normal','x_axis'].map(k=>reals(ownSurf,k)):
          {control:V.v,axis:axes.map(x=>[x.p,x.nc,x.K.v.slice(0,x.nk).flatMap((k,i)=>Array(x.M.v[i]).fill(k))]),
           bounds:['original_uint','original_vint','extended_uint','extended_vint'].map(k=>reals(d,k))};
        return {uvCurve,model,params:['parm_1','parm_2'].flatMap(k=>reals(t,k)),
          xyz:['point_1','point_2'].map(k=>reals(t,k)),vertex:reals(a,'pvec'),fin:q.index,edgeCurveWord:xt.subarray(span(e,'curve').start,span(e,'curve').end).toString('hex'),edgeCurveDecoded:e.values.curve,curve:t?.name??null,curveId:t?.index??null,rawSense:q.values.sense,
          basis:bs?.name??null,basisId:bs?.index??null,surface:ownSurf.name,surfaceId:ownSurf.index,face:face.index,
          spSurface:bs?.name==='SP_CURVE'?bs.values.surface:null,
          spBasis:bs?.name==='SP_CURVE'?bs.values.b_curve:null,
          bounds:t?.name==='TRIMMED_CURVE'?[t.values.parm_1,t.values.parm_2].map(Number.isFinite):null};
      });
   }):null;
'''+k)
print(s.replace('rat,dim,\n','rat,dim,trims,\n'))
