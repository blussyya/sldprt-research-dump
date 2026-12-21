"""Add the scoped reciprocal FIN proof to EXP1788's active source replay."""
from pathlib import Path
import sys
src, peer=map(Path,sys.argv[1:])
text=src.read_text()
fn='function curveWitness('
slot='return {aux:si,owner:ptr(t,'
assert text.count(fn)==text.count(slot)==1
text=text.replace(fn,peer.read_text()+'\n'+fn)
text=text.replace(slot,'return {...([603,696,1197].includes(si)&&es.values.owner===2&&h.startsWith("3c4752f1")?{peerGeometry:boundaryPeer(l,r,b,t)}:{}),aux:si,owner:ptr(t,')
sys.stdout.write(text)

