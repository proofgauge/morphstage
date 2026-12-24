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
const {forwardKinematics} = fromStudio('./src/gnm/lbs.ts');
const motion = fromStudio('./src/motion/engine.ts');
const {applyLife} = fromStudio('./src/motion/life.ts');
const wardrobe = fromStudio('./src/wardrobe/build.ts');
const waist = fromStudio('./src/wardrobe/sportWaistEase.ts');
const {coupleShellWind} = fromStudio('./src/wardrobe/collide.ts');
const fx = fromStudio('./src/weather/fx.ts');
const preset = name => JSON.parse(fs.readFileSync(path.resolve(root, '../../presets', name), 'utf8'));

// Exercise the real validated loader but serve its four whitelisted files
// from the authorized local pack, never an HTTP endpoint.
globalThis.fetch = async url => {
  assert.match(url, /^\/gnm\/(body\.json|body\.bin|parts\.bin|rig\.json)$/);
  const buf = fs.readFileSync(path.join(root, '../../assets', url.slice(1)));
  return new Response(buf, {status: 200, headers: {
    'content-type': url.endsWith('json') ? 'application/json' : 'application/octet-stream',
  }});
};

function profiles(asset) {
  const b = preset('studio_turntable.json').character.morphs;
  const bipolar = new Set(['face_depth','brow_depth','nose_projection','cheek_prominence','jaw_sharpness',
    'chest_volume','bust_size','pectoral_definition','ribcage_width','waist_hip_ratio']);
  const neutral = Object.fromEntries(asset.manifest.morphs.map(n => [n, bipolar.has(n) ? .5 : 0]));
  const heavy = {...b, height:.08, weight:.95, belly:.95, hip:.9, waist_hip_ratio:.9, chest_volume:.75,
    shoulder:.7, muscle:.35, limb_length:.2};
  const tall = {...b, height:.95, weight:.18, gender:.95, shoulder:.12, hip:.95, bust_size:.95,
    chest_volume:.95, limb_length:.95, muscle:.2};
  return {neutral, default:b, athletic:preset('athletic_walk.json').character.morphs, tall,
    weightOnly:{...heavy,belly:0}, bellyOnly:{...heavy,weight:.15}};
}

function compare(asset, morph, clip) {
  const t = .36;
  let pose = motion.evaluateAnimation(clip,t);
  pose = applyLife(pose,t,undefined);
  pose = motion.applyRom(motion.applyAnatomy(pose),asset.rig.rom);
  const rest = gnm.applyMorphs(asset,morph,motion.correctiveWeights(pose));
  const bind = gnm.applyJointMorphs(asset,morph);
  const fk = forwardKinematics(bind,asset.jointParent,motion.poseToLocal(pose,asset.manifest.jointNames),pose.root);
  const style = wardrobe.resolveWardrobe('sport_set','#1f7a4d');
  const build = a => wardrobe.buildWardrobe(a,rest,style,bind);
  const byName = (layers,name) => layers.find(layer => layer.name === name);
  const fitted = build(asset);
  let original;
  const fit = waist.fitSportWaistEase;
  // Standalone CommonJS diagnostic: disable this one fit to reconstruct the
  // true comparison top; restore before verifying any candidate behavior.
  try {
    waist.fitSportWaistEase = (_asset,_rest,top) => top.positions;
    original = build(asset);
  } finally {
    waist.fitSportWaistEase = fit;
  }
  const top = byName(fitted,'top'), bottom = byName(fitted,'bottom'), ref = top.fitWindReference;
  const oldTop = byName(original,'top'), oldBottom = byName(original,'bottom');
  assert.equal(ref.rows.length,426);
  const rows = new Set(ref.rows);
  const reconstructed = top.positions.slice();
  ref.rows.forEach((row,k) => reconstructed.set(ref.positions.subarray(3*k,3*k+3),3*row));
  assert.deepEqual(reconstructed,oldTop.positions);
  assert.deepEqual(bottom.positions,oldBottom.positions);
  const skin = layer => wardrobe.skinLayer(layer,asset,fk.joints,fk.rotations,bind);
  const before = skin(oldTop), after = skin(top), under = skin(bottom);

  const winds = [
    {strength:0,gust:0,turbulence:0}, {strength:0,gust:.25,turbulence:.2},
    {strength:.8,gust:.35,turbulence:.25}, {strength:.85,gust:.35,turbulence:.3},
  ];
  for (const wind of winds) {
    const force = fx.windForce(fx.resolveWind({...wind,direction_deg:40}),t,[0,0,0]);
    const sample = points => fx.applyWindGarment(points,force,t,wind.turbulence,1);
    const blown = sample(before);
    const next = waist.windOnMaterial(ref,after,bind,fk.joints,fk.rotations,points => {
      assert.deepEqual(points,before); return sample(points);
    });
    for (let i=0; i<after.length; i++) if (!rows.has(Math.floor(i/3))) {
      assert.equal(next.posed[i],blown[i]);
    }
    const couple = (positions,skinned,carry) => coupleShellWind([
      {layer:top,skinned,posed:positions,fitWindDelta:carry},
      {layer:bottom,skinned:under,posed:sample(under)},
    ])[1].posed;
    assert.deepEqual(couple(blown,before),couple(next.posed,after,next.delta));
    if (!wind.strength && !wind.turbulence) assert.deepEqual(next.posed,after);
  }
  assert.equal(byName(build({...asset,jointMorphs:undefined}),'top').fitWindReference,undefined);
}

async function main() {
  const asset = await gnm.loadGnmAsset();
  assert.equal(asset.manifest.sourceWeightsSha256,'262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353');
  assert.equal(asset.manifest.vertexCount,37105);
  assert.ok(asset.jointMorphs);
  const p = profiles(asset);
  const cases = [...Object.keys(p).map(key => [key,'walk_cycle']), ['athletic','pray_orans'], ['tall','pray_orans']];
  for (const [key,clip] of cases) {
    compare(asset,p[key],clip);
    console.log(key,clip,'PASS: original reference, 4 winds, coupled lower, legacy untagged');
  }
}
main().catch(error => { console.error(error); process.exitCode=1; });
