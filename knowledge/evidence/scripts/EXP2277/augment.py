from pathlib import Path
import json
import sys
p=Path(sys.argv[1]);s=p.read_text()
a='    bump(counts,\'eligibleUnchangedTrim\');'
assert s.count(a)==1
s=s.replace(a,a+"""
    const peerLoop=get(peer,'loop'),peerFace=get(peerLoop,'face'),peerSurface=get(peerFace,'surface'),peerTrim=get(peer,'curve');
    const peerBasis=get(peerTrim,'basis_curve'),peerCurve=get(peerBasis,'b_curve'),peerCurveData=get(peerCurve,'nurbs');
    const peerLoops=peerFace?.name==='FACE'?cycle(get(peerFace,'loop'),'LOOP','next','face',peerFace):null;
    const peerFins=peerLoop?.name==='LOOP'?cycle(get(peerLoop,'fin'),'FIN','forward','loop',peerLoop,'backward'):null;
    const back=!!(peerFace?.name==='FACE'&&peerFace!==f&&body(peerFace)===B&&peerLoops?.has(peerLoop.index)&&peerFins?.has(peer.index)&&
                    get(peerSurface,'owner')===peerFace&&get(get(get(peer,'forward'),'other'),'vertex')===get(peer,'vertex'));
    const bind=back&&peerTrim?.name==='TRIMMED_CURVE'&&get(peerTrim,'owner')===peer&&peerBasis?.name==='SP_CURVE'&&get(peerBasis,'surface')===peerSurface&&
              peerCurve?.name==='B_CURVE'&&peerCurveData?.name==='NURBS_CURVE'&&get(peerCurve,'data')?.name==='CURVE_DATA';
    const state=(n,k)=>{const v=n?.values[k];return Number.isFinite(v)&&v>0?'positive':v===undefined?'absent':v===null?'null':'nonpositive';};
    const peerInfo={fin:peer.index,loop:peerLoop?.index??null,face:peerFace?.index??null,surface:peerSurface?.index??null,
     support:peerSurface?.name??null,trim:peerTrim?.index??null,trimType:peerTrim?.name??null,exactFaceChain:back,typedSPTrim:!!bind,
     degree:bind?literal(peerCurveData,'degree','n'):null,periodic:bind?literal(peerCurveData,'periodic','l'):null,
     rational:bind?literal(peerCurveData,'rational','l'):null,edgeWord:state(edge,'tolerance'),
     ownVWord:state(get(fin,'vertex'),'tolerance'),peerVWord:state(get(peer,'vertex'),'tolerance')};
""")
if len(sys.argv)==3:
    preflight=json.loads(Path(sys.argv[2]).read_bytes())
    C=next(r for r in preflight if r['peer']['typedSPTrim'] and r['peer']['exactFaceChain']
        and r['peer']['support']=='PLANE' and r['peer']['degree']==1 and not r['peer']['periodic'] and not r['peer']['rational'])
    assert preflight==sorted(preflight,key=lambda r:(r['h'],r['edge']))
    selector='h==='+json.dumps(C['h'])+'&&edge.index==='+str(C['edge'])
    src='''    let pairInput=null;
    if(%s){
      assert(bind&&peerSurface.name==='PLANE');
      const nc=peerCurveData;
      const arr=(n,k,type)=>{const v=get(n,k);assert(v?.name===type);return v;};
      const n={d:literal(nc,'degree','n'),n:literal(nc,'n_vertices','d'),dim:literal(nc,'vertex_dim','n'),
        rational:literal(nc,'rational','l'),periodic:literal(nc,'periodic','l'),
        c:rawFloat(arr(nc,'bspline_vertices','BSPLINE_VERTICES'),'vertices','f'),
        knots:rawFloat(arr(nc,'knots','KNOT_SET'),'knots','f'),
        mult:literal(arr(nc,'knot_mult','KNOT_MULT'),'mult','n')};
      pairInput={uv:n,plane:['pvec','normal','x_axis'].map(k=>rawFloat(peerSurface,k,'v')),
        par:['parm_1','parm_2'].map(k=>rawFloat(peerTrim,k,'f')),points:['point_1','point_2'].map(k=>rawFloat(peerTrim,k,'v')),
        edgeWord:rawFloat(edge,'tolerance','f'),
        vertexWords:[get(peer,'vertex'),get(fin,'vertex')].map(v=>rawFloat(v,'tolerance','f')),
        vertexIds:[get(peer,'vertex').index,get(fin,'vertex').index]};
    }
''' % selector
    s=s.replace('    candidates.push({body:',src+'    candidates.push({pairInput,peerInfo,body:')
else:
    s=s.replace('    candidates.push({body:', '    candidates.push({peerInfo,body:')
print(s,end='')
