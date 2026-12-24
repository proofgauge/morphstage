// Local-only parity probe for check_eye_pivot_gaze.py; never contacts an HTTP server.
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { actorEyeAsset, loadGnmAsset } from '../packages/studio/src/gnm/load.ts';

const { profiles, expected } = JSON.parse(readFileSync(0, 'utf8'));
const allow = new Set(['body.json', 'body.bin', 'parts.bin', 'rig.json']);
globalThis.fetch = async (url) => {
  const name = String(url).slice('/gnm/'.length);
  if (url !== '/gnm/' + name || !allow.has(name)) throw Error('Unexpected GNM request');
  return new Response(readFileSync(join(process.argv[2], name)));
};
const base = await loadGnmAsset();
if (!base.eyeBind) throw Error('Missing optional ocular bind');
for (const [label, state] of Object.entries(profiles)) {
  const array = actorEyeAsset(base, state).jointBind;
  const hash = createHash('sha256').update(new Uint8Array(array.buffer, array.byteOffset, array.byteLength)).digest('hex');
  if (hash !== expected[label]) throw Error('Python and Studio differ: ' + label);
}
console.log('PASS: actual Studio loader and Python/Studio f32 bind bytes match in all profiles.');
