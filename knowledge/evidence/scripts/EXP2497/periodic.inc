      if(term.interval.periodic===1){
         const U=get(B,'nurbs'),R=get(U,'bspline_vertices'),K=get(U,'knots'),M=get(U,'knot_mult');
         const pack=(n,k)=>{const s=floats(n,k);assert(s);return s.v.map((_,i)=>located(s.s,i));};
         const packChart=H0=>H0?.name==='PLANE'?{type:H0.name,node:H0.index,O:words(H0,'pvec',3),N:words(H0,'normal',3),X:words(H0,'x_axis',3)}:
                H0?.name==='CYLINDER'?{type:H0.name,node:H0.index,O:words(H0,'pvec',3),A:words(H0,'axis',3),X:words(H0,'x_axis',3),R:words(H0,'radius',1)}:
                {type:H0?.name??null,node:H0?.index??null};
         const peerFace=get(get(other,'loop'),'face'),peerHost=get(peerFace,'surface'),peerSP=get(get(other,'curve'),'basis_curve');
         const q=term.interval.declaredKnots;
         term.periodicInput={controls:pack(R,'vertices'),knots:pack(K,'knots').slice(0,q),mult:integers(M,'mult',2).slice(0,q),
               chart:packChart(H),peerScope:faceScope(other),peerFace:peerFace?.index??null,peerHost:packChart(peerHost),peerStoredHost:ptr(peerSP,'surface')};
      }
