   const nc=axes.map(x=>x.nc), extracted=code(n,'surface_form')[1]===9&&axes.every(x=>x.p===3);
   const grid=extracted?{rat,dim,axis:axes.map(x=>[x.p,x.nc,x.periodic,x.K.v.slice(0,x.nk),x.M.v.slice(0,x.nk)]),
                       ctl:xt.subarray(...V.extent).toString('hex')}:null;
