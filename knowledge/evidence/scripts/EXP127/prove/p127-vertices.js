// Where the face's vertices sit on the fitted rows (u of the nearest row point, and how far off).
const E=require('./exact'),L=require('./lib'),fs=require('fs');
const FACE=+process.argv[2],f=JSON.parse(fs.readFileSync(process.argv[3]));
const s={du:f.surface.du,dv:f.surface.dv,ku:f.surface.ku,kv:f.surface.kv,ctrl:f.surface.ctrl,weights:f.surface.weights};
const X=E.setup(FACE),N=E.load();
const vs=new Set();for(const l of X.face.loops)for(const co of l.coedges){const e=N.edges.get(co.edge);if(e.v)e.v.forEach(v=>vs.add(v));}
for(const id of vs){const p=N.vertices.get(id).p;
  for(const vb of [0,1]){let bu=0,bd=Infinity;for(let i=0;i<=100000;i++){const u=i/100000,d=L.dist(L.surf(s,u,vb).p,p);if(d<bd){bd=d;bu=u;}}
    console.log(`vertex ${id}: row v=${vb} nearest at u=${bu.toFixed(5)}, ${bd.toExponential(2)} m`);}}
