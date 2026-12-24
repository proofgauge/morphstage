/* Opt-in, CPU-only diagnostic using Studio's installed TypeScript.
 * No network, browser, output files or bundled model data. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../packages/studio');
const fromStudio = require('node:module').createRequire(path.join(root, 'package.json'));
const ts = fromStudio('typescript');
require.extensions['.ts'] = (mod, filename) => {
  assert.ok(filename.startsWith(path.join(root, 'src') + path.sep));
  const source = fs.readFileSync(filename, 'utf8');
  const {outputText} = ts.transpileModule(source, {compilerOptions: {
    target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS,
    esModuleInterop: true, resolveJsonModule: true,
  }});
  mod._compile(outputText, filename);
};

const gnm = fromStudio('./src/gnm/load.ts');
const wardrobe=fromStudio('./src/wardrobe/build.ts');
const {sportHemSurface}=fromStudio('./src/wardrobe/sportContinuousHem.ts');
const crypto=require('node:crypto');
// Exercise the real validated loader but serve its four whitelisted files
// from the authorized local pack, never an HTTP endpoint.
globalThis.fetch = async url => {
  assert.match(url, /^\/gnm\/(body\.json|body\.bin|parts\.bin|rig\.json)$/);
  const buf = fs.readFileSync(path.join(root, '../../assets', url.slice(1)));
  return new Response(buf, {status: 200, headers: {
    'content-type': url.endsWith('json') ? 'application/json' : 'application/octet-stream',
  }});
};

async function main() {
  const asset=await gnm.loadGnmAsset();
  assert.equal(asset.manifest.sourceWeightsSha256,'262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353');
  const fixture=require('../tests/fixtures/sport_continuous_hem_hashes.json');
  // Explicit little-endian encoding to match Python, independent of host.
  function digest(arr,type) {
    const buf=Buffer.alloc(arr.length*4);
    arr.forEach((v,i)=>type==='u32'?buf.writeUInt32LE(v,4*i):buf.writeFloatLE(v,4*i));
    return crypto.createHash('sha256').update(buf).digest('hex');
  }
  for(const test of fixture.cases) {
    const style={...wardrobe.resolveWardrobe('sport_set','#1f7a4d'),sleeve_length:test.sleeve};
    const layers=wardrobe.buildWardrobe(asset,asset.positions,style,asset.jointBind);
    const resolved=layers.map(layer=>({layer,posed:layer.positions}));
    for(const item of resolved.filter(i=>['top','bottom'].includes(i.layer.name))) {
      const ids=item.layer.sources, phase=item.layer.name==='top'?7:28;
      item.posed=Float32Array.from({length:3*ids.length},(_,i)=>
        (((ids[Math.floor(i/3)]*13+phase+(i%3)*123)%1024)-512)/256);
    }
    const cut=sportHemSurface(asset,style.preset,resolved);
    assert.equal(cut.positions.length/3,test.vertices);
    assert.equal(cut.indices.length/3,test.triangles);
    assert.equal(digest(cut.indices,'u32'),test.indices_sha256);
    assert.equal(digest(cut.positions,'f32'),test.synthetic_xyz_sha256);
    console.log('PASS',test.sleeve,test.vertices,'vertices',test.triangles,'triangles; Python/Studio identical.');
  }
}
main().catch(error=>{console.error(error);process.exitCode=1});
