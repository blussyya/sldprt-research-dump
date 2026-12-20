"""Keep the existing raw FIN and source curve guards, add exact loop predicates."""
from pathlib import Path
import sys
source, extension = map(lambda p: Path(p).read_text(), sys.argv[1:])
key='const contain=containment(geom,outer,planeN,direction,exactOffPlane===0,exactPlacement);'
assert source.count(key)==1
addition='''
 const extended=simpleContainment(geom,outer,planeN,direction,exactOffPlane===0,exactPlacement);
 if(extended?.status==='strict simple-loop containment'){
   extended.swappedOuterControl=shapeSwap(geom,outer,planeN,direction);
 }
'''
def_shape='''function shapeSwap(A,outer,n,d){
 const wrong=A.findIndex((_,i)=>i!==outer);
 return simpleContainment(A,wrong,n,-d,true,true).status;
}
'''
source=source.replace(key,key+addition)
source=source.replace('exactOffPlane,contain};','exactOffPlane,contain,extended};')
source=source.replace('contain:r.contain}))','contain:r.contain,extended:r.extended}))')
assert 'extended:r.extended' in source
print(source.replace("function containment(", extension+def_shape+"\nfunction containment(", 1))
