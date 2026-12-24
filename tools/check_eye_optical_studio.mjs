// Local-only verified pack parity/rejection probe. Never fetches a remote asset.
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { opticalCosEdges, opticalWeights } from '../packages/studio/src/gnm/eyeOptics.ts';
import { eyeMaterialGroups } from '../packages/studio/src/gnm/eyeMaterials.ts';

const [pack,legacy,pupilless]=process.argv.slice(2);
if(!pack||!legacy)throw Error('Specify private optical and original packs');
const expected=JSON.parse(readFileSync(0,'utf8'));
const allowed=new Set(['body.json','body.bin','parts.bin','rig.json']);
let calls=0;
async function load(directory, mutate){
  const manifest=JSON.parse(readFileSync(join(directory,'body.json'),'utf8'));
  const body=Uint8Array.from(readFileSync(join(directory,'body.bin')));
  if(mutate)mutate(manifest,body);
  globalThis.fetch=async(path)=>{
    const name=String(path).slice('/gnm/'.length);
    if(path!=='/gnm/'+name||!allowed.has(name))throw Error('Unexpected local request');
    if(name==='body.json')return new Response(JSON.stringify(manifest));
    if(name==='body.bin')return new Response(body);
    return new Response(readFileSync(join(directory,name)));
  };
  // A fresh module for each optional parser case avoids a prior validated cache.
  const {loadGnmAsset}=await import('../packages/studio/src/gnm/load.ts?ocular='+calls++);
  return loadGnmAsset();
}
const hash=a=>createHash('sha256').update(new Uint8Array(a.buffer,a.byteOffset,a.byteLength)).digest('hex');
const original=await load(legacy);
if(original.eyeOptics)throw Error('Legacy source unexpectedly contains optical extension');
if(pupilless){
  const old=await load(pupilless);
  if(old.eyeOptics||old.masks.pupil)throw Error('Unexpected optical or pupil extension in legacy pack');
  if(eyeMaterialGroups(old.parts.eye,old.masks.iris).counts[2]!==0)throw Error('Invented pupil in legacy pack');
}

const a=await load(pack);
if(!a.eyeOptics)throw Error('Optional source extension missing');
const {directions,angles}=a.eyeOptics,e=opticalCosEdges(angles),weights=new Float32Array(directions.length);
for(let j=0;j<directions.length;j+=3)weights.set(opticalWeights(directions[j],directions[j+1],directions[j+2],e),j);
for(const [key,val] of Object.entries({directions,angles,edges:e,weights})){
  if(hash(val)!==expected[key])throw Error('Actual pack parity mismatch: '+key);
}
const cases={
  nanDirection:(m,b)=>new DataView(b.buffer).setFloat32(m.chunks.eyeOpticalDirs.offset,NaN,true),
  excessiveDirection:(m,b)=>new DataView(b.buffer).setFloat32(m.chunks.eyeOpticalDirs.offset,1.01,true),
  outOfRangeAngle:(m,b)=>new DataView(b.buffer).setFloat32(m.chunks.eyeOpticalAngles.offset,181,true),
  shiftedMidpoint:(m,b)=>{const d=new DataView(b.buffer),off=m.chunks.eyeOpticalAngles.offset;d.setFloat32(off,d.getFloat32(off,true)+.2,true);},
  partial:m=>delete m.chunks.eyeOpticalAngles,
  missingPupil:m=>delete m.chunks.mask_pupil,
  sameCountFakePupil:(m,b)=>{
    const pupil=m.chunks.mask_pupil.offset, iris=m.chunks.mask_iris.offset;
    let a=-1,c=-1;
    for(let i=0;i<m.vertexCount;i++){if(a<0&&b[pupil+i])a=i;if(c<0&&b[iris+i]&&!b[pupil+i])c=i;}
    if(a<0||c<0)throw Error('Original mask fixture lacks vertices');
    b[pupil+a]=0;b[pupil+c]=1;
  },
};
for(const [label,mutate] of Object.entries(cases)){
  let rejected=false;
  try{await load(pack,mutate);}catch(err){
    if(!String(err).includes('Invalid or incomplete GNM runtime pack'))throw err;
    rejected=true;
  }
  if(!rejected)throw Error('Accepted malformed optical packet '+label);
}
console.log('PASS: real Studio sparse dirs/angles/cos edges/770 vertex weights byte parity; seven malformed optional packets rejected; legacy path retained.');
