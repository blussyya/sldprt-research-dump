'use strict';
// EXP-639. Check scoped body tails with the configuration archive reader.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,src]=process.argv.slice(2).map(x=>p.resolve(x));
const {open}=require('../EXP231/plane_owners.js');
const {streams}=require(p.join(src,'src/parasolid/partition.js'));
const seen=new Set(), counts={}, detail={}, rows=[];
const add=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const base of ['test files new','test files online','test files original'].map(x=>p.join(root,x))){
 for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const buf=fs.readFileSync(p.join(base,rel)),d=createHash('sha256').update(buf).digest('hex');
  if(seen.has(d))continue;seen.add(d);
  const m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,d+'.json.gz')))), c=m.version;
  for(const s of m.streams.filter(t=>t.type==='Config-N-ResolvedFeatures')){
   let q;try{q=open(streams(buf),s.name);}catch{continue;}
   const {r,b,tops}=q, nodes=new Map(tops.filter(x=>x?.id!==undefined).map(o=>[o.id,o]));
   for(const o of tops){
    if(!o?.scope?.length)continue;
    for(const sc of o.scope){
     if(sc.body?.class!=='moCompSolidBody_c')continue;
     add('scopes');
     const named=sc.body.face?.reps?.[0]?.fr;
     const v=named?.ref?r.objects.get(named.ref):named;
     const earlier=nodes.get(v?.feature);
     const end=sc.body.end,ref=sc.body.face;
     const kind=sc.kinds?.length??null, body=sc.body.at;
     const read={body,face:ref?.at,end,endRep:ref?.reps?.at(-1)?.end,kinds:sc.kinds,
                 suffix:sc.x,after:o.h2};
     for(const [j,x] of (sc.x??[]).entries()){
      add('word'+j+'SameAsEnclosing',Number(x===o.id));
      add('word'+j+'SameAsNamedSource',Number(x===v?.feature));
      add('word'+j+'NamesOtherEarlierFeature',Number(x!==v?.feature&&nodes.get(x)?.at<o.at));
     }
     const chooser=o.bodies;const last=end+4*(kind+1+3), ch=chooser?.at??-1;
     add('firstChooserHasParaCount',Number(chooser?.class==='moPerBodyChooserData_c'));
     add('firstChooserAtExactPredictedOffset',Number(ch===last+8));
     add('sourceIndependentNode',Number(Boolean(earlier)));
     add('scopeBodyDeclaration',Number(b.readUInt16LE(body)===65535));
     add('chooserDeclaration',Number(ch>=0&&b.readUInt16LE(ch)===65535));
     const common=[c,kind,last-end,ch-last,sc.x,read.after];
     const k=JSON.stringify(common);detail[k]=(detail[k]??0)+1;
     rows.push([d.slice(0,8),s.id,c,o.at,o.id,sc.body.at,ref?.at,end,ref?.reps?.at(-1)?.end,
               o.bodies?.at,v?.feature,sc.kinds,sc.x,read.after]);
    }
   }
  }
 }
}
console.log(JSON.stringify({counts,detail,rows},null,2));
