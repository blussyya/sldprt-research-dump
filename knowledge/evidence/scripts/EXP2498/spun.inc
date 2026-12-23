         if(peerHost?.name==='SPUN_SURF'){
            const P0=get(peerHost,'profile'),profile={type:P0?.name??null,node:P0?.index??null,owner:field(P0,'owner'),sense:savedSense(P0)};
            const packFields=(n,ks)=>Object.fromEntries(ks.map(k=>[k,words(n,k,Array.isArray(n.values[k])?n.values[k].length:1)]));
            if(P0?.name==='LINE')Object.assign(profile,packFields(P0,['pvec','direction']));
            if(P0?.name==='CIRCLE')Object.assign(profile,packFields(P0,['centre','normal','x_axis','radius']));
            if(P0?.name==='ELLIPSE')Object.assign(profile,packFields(P0,['centre','normal','x_axis','major_radius','minor_radius']));
            term.periodicInput.peerSpun={id:peerHost.index,owner:field(peerHost,'owner'),sense:savedSense(peerHost),
                ...packFields(peerHost,['base','axis','start','end','start_param','end_param','x_axis','scale']),
                profilePointer:field(peerHost,'profile'),profile};
         }
