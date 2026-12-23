            const T0=get(other,'curve'),S0=get(T0,'basis_curve'),B0=get(S0,'b_curve'),U0=get(B0,'nurbs');
            if(T0?.name==='TRIMMED_CURVE'&&get(T0,'owner')===other&&S0?.name==='SP_CURVE'&&get(S0,'surface')===peerHost&&B0?.name==='B_CURVE'&&U0?.name==='NURBS_CURVE'){
               const R0=get(U0,'bspline_vertices'),K0=get(U0,'knots'),M0=get(U0,'knot_mult');
               const n0=integers(U0,'n_knots',4)[0];
               term.periodicInput.peerUV={trim:T0.index,sp:S0.index,bCurve:B0.index,nurbs:U0.index,
                   controls:pack(R0,'vertices'),knots:pack(K0,'knots').slice(0,n0),mult:integers(M0,'mult',2).slice(0,n0),
                   sense:[savedSense(other),savedSense(T0),savedSense(S0),savedSense(B0)],closed:integers(U0,'closed',1)[0]};
            }
