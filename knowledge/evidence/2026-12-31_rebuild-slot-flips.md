# 2026-12-31 · A slot changes sides on three successive rebuilds

The slot alternates between negative and positive Z in four saves of one part. All eight native POINT records change sides together, while the XML value of D3 in Szkic9 stays at 8 mm.

## Comparison

We used the supplier's rebuild order. We read the first Parasolid transmit in Config-0-Partition independently of DisplayLists. We compared the sorted XYZ triples from the solid with the vertices of the two four-vertex display faces after rounding each coordinate to 0.0001 mm. Reflecting Z on odd saves makes all four native point sets match the first. Swapping the first two input files makes the signed coordinate check fail.

## Measurements

| Rebuilds | Input stem | Equation anchor (bytes) | Config coordinate (mm) | Native slot Z range (mm) | Ghost WORLD IDs |
|---:|---|---:|---:|---:|---:|
| 0 | nothing | 24168 | −8 | −6.0175 to −3.9762 | 9 |
| 1 | oneflip | 24148 | +8 | +3.9762 to +6.0175 | 10 |
| 2 | twoflips | 24148 | −8 | −6.0175 to −3.9762 | 11 |
| 3 | threeflips | 24154 | +8 | +3.9762 to +6.0175 | 12 |

In decompressed Contents/Config-0, count from zero to the first D in the UTF-16LE equation `"D3@Szkic9"=-("r1"+"d"*2)`. The equation stays identical. At anchor +66 the little-endian binary64 value stays at +0.008 m. Six nearby values alternate sign at the offsets in the check below. These offsets apply to this family of saves only. The 8 mm magnitude describes a different location from the trimmed slot corners.

Only bytes 288 and 292 change in the first inflated GhostPartition transmit. They belong to WORLD.highest_id and WORLD.current_id. Both increase together on each save.

## 2026-12-31 · Reported sign control

The person who supplied the four saves reports that the slot appeared to stop changing sides after they removed the leading minus from the D3 equation in SolidWorks. This implicates the sign in this part. We received no positive-equation saves or rebuild count for this control.

## 2026-12-31 · Reported hold from both sides

In a follow-up, the supplier reported that removing the minus preserved whichever direction the slot already faced. This supports HOLD from both starting sides. The earlier four saves establish TOGGLE with the negative equation. Together these observations fit a T flip-flop model for this part, with T = 0 for positive and T = 1 for negative. Only the negative sequence has file evidence.

## Not checked yet

First test a single equation with an independent input that selects the sign. From A, apply hold, toggle, hold, toggle. Expect A, B, B, A. Record any motion when the input changes separately from motion on each explicit rebuild.

To test coupling, measure the distance from a moving sketch point to a fixed reference on one side of the sketch. Verify that the two readings differ. D3 alone reports the same magnitude on both sides. Use the measured distance to choose the sign for a second sketch. Log both sides before and after each rebuild to determine whether the second sketch sees the old or new state of the first.

The solver mechanism, save-only behavior and persistence across reopening remain untested.

## Reproduce

Save the [check](#check) as `src/check.cjs` in [solidworks-converters at b843b097](https://github.com/blussyya/solidworks-converters/tree/b843b097bdd425a4b05c600b3b6f3ac901a3202f). Run Node.js 24 with the four local SLDPRT files in table order. The source parts remain private.

```sh
node src/check.cjs nothing.SLDPRT oneflip.SLDPRT twoflips.SLDPRT threeflips.SLDPRT
```

### Raw output

Each row gives the input SHA-256, anchor offset, signed coordinate, distinct native Z values and WORLD.current_id.

```text
2cbf33a27c6666b06a08d599b181efb470b80f06e83c2ed600840a58a6e4563c 24168 -8 -6.0175,-3.9762 9
8e44620ee3d2e6232b3c629ee9302d9139ca0f72fe23c90ea56d48a49115e98e 24148 8 3.9762,6.0175 10
76768d19ce2ec10fb9db1b908eb4010408241879159743205122b994ab81bb9d 24148 -8 -6.0175,-3.9762 11
dda8a1cf376fe17cb6fb6e664d5abcfdd6f9834c7162b7a72546abc49531defc 24154 8 3.9762,6.0175 12
```

### Check

```js
const fs = require('node:fs'), z = require('node:zlib')
const assert = require('node:assert/strict')
const {createHash} = require('node:crypto')
const modern = require('./container/modern')
const xt = require('./parasolid/xt')
const display = require('./display')
const raw = b => z.inflateRawSync(b), inflate = b => z.inflateSync(b)
const mm = x => +(1000*x).toFixed(4)
const rows = points => points.map(p => Array.from(p,mm).join(',')).sort()
let ghost0, points0
const files = process.argv.slice(2)
assert.equal(files.length,4)
for (const [i,file] of files.entries()) {
  const data = fs.readFileSync(file)
  const s = modern.decompressOpenSX(data,raw,inflate)
  const cfg = s['Contents/Config-0']
  const eq = Buffer.from('"D3@Szkic9"=-("r1"+"d"*2)','utf16le')
  const p = cfg.indexOf(eq)+2
  assert(p>=2 && cfg.lastIndexOf(eq)===p-2)
  const sketch = s['swXmlContents/KeyWords'].toString('utf8').match(/<Sketch [^>]*Name="Szkic9"[^>]*>.*?<\/Sketch>/s)[0]
  assert(sketch.includes('<Dimension Name="D3">8</Dimension>'))
  const sign = i%2 ? 1 : -1
  // Little-endian f64 in metres, relative to the D in D3.
  assert.equal(cfg.readDoubleLE(p+66),0.008)
  for (const off of [-3559,-3535,-3511,-3487,-2064,-2040])
    assert.equal(cfg.readDoubleLE(p+off),sign*0.008)
  function first(name,count) {
    const b = inflate(s['Contents/Config-0-'+name].subarray(28))
    const r = xt.parse(b,true)
    assert(r.terminated && !r.error && !r.unresolved.length)
    assert.equal(r.nodes.length,count)
    return [b,r.nodes]
  }
  const [,nodes] = first('Partition',177)
  const points = nodes.filter(n=>n.name==='POINT').map(n=>n.values.pvec)
  assert.equal(points.length,8)
  assert(points.every(v=>sign*v[2]>0))
  if (!i) points0 = rows(points)
  assert.deepEqual(rows(points.map(([x,y,z])=>[x,y,-sign*z])),points0)
  const dl = display.extractDisplayLists(s['Contents/DisplayLists'],false)
  const mesh = dl.faces.filter(f=>f.vertexCount===4).flatMap(f=>
    [0,3,6,9].map(j=>f.vertices.slice(j,j+3)))
  assert.deepEqual(rows(mesh),rows(points))
  const [ghost,gn] = first('GhostPartition',12)
  const w = gn.find(n=>n.name==='WORLD').values
  assert.deepEqual([w.highest_id,w.current_id],[9+i,9+i])
  if (!i) ghost0 = ghost
  else assert.deepEqual([...ghost.keys()].filter(j=>ghost[j]!==ghost0[j]),[288,292])
  console.log(createHash('sha256').update(data).digest('hex'),p,sign*8,
    [...new Set(points.map(v=>mm(v[2])))].sort((a,b)=>a-b).join(','),w.current_id)
}
```
