import type { GnmAsset } from '../gnm/load';
import { progressFor } from './businessSleeve';

const DOMINANCE = 0.5;
type Vec = [number, number, number];

/** The exact neutral neckline cut shared by source selection and collar fitting. */
export function sportNeckCutMask(asset: GnmAsset): Uint8Array {
  const names=asset.manifest.jointNames;
  const neckIds=new Set(['neck','head','left_eye','right_eye'].map(name=>{
    const index=names.indexOf(name);
    if(index<0) throw new Error(`Missing sport pattern joint: ${name}`);
    return index;
  }));
  const cut=new Uint8Array(asset.positions.length/3);
  for(let i=0;i<cut.length;i++){
    let weight=0;
    for(let k=0;k<4;k++) if(neckIds.has(asset.skinIndex[4*i+k])) weight+=asset.skinWeight[4*i+k];
    cut[i]=asset.masks.head[i]||weight>=DOMINANCE?1:0;
  }
  return cut;
}

/** Neutral source patterns for the sport tee and shorts, not clinical anatomy. */
export function sportPatternFaces(asset: GnmAsset, sleeveLength: number): { top: Uint8Array; bottom: Uint8Array } {
  const names = asset.manifest.jointNames;
  const count = asset.positions.length / 3;
  const index = (name: string): number => {
    const i = names.indexOf(name);
    if (i < 0) throw new Error(`Missing sport pattern joint: ${name}`);
    return i;
  };
  const point = (name: string): Vec => {
    const i = 3 * index(name);
    return [asset.jointBind[i], asset.jointBind[i+1], asset.jointBind[i+2]];
  };
  const weightOf = (group: Set<string>): Float64Array => {
    const ids = new Set(Array.from(group, index));
    const out = new Float64Array(count);
    for (let i=0; i<count; i+=1) {
      for (let k=0; k<4; k+=1) {
        const at=4*i+k;
        if (ids.has(asset.skinIndex[at])) out[i]+=asset.skinWeight[at];
      }
    }
    return out;
  };
  const sleeve = Math.max(0, Math.min(1, sleeveLength));
  const neckCut = sportNeckCutMask(asset);
  const allowed = new Uint8Array(count);
  const sleeveFaces = new Uint8Array(asset.indices.length/3);
  const upperGroup = new Set<string>();
  for (let i=0; i<count; i+=1) {
    allowed[i] = asset.masks.skin[i] && !neckCut[i] ? 1 : 0;
  }
  for (const side of ['left','right']) {
    const hand = new Set(names.filter(n=>n===`${side}_hand` || n.startsWith(`${side}_hand_`)));
    const distal = new Set([...hand,`${side}_arm`,`${side}_elbow`]);
    const upper = new Set([...distal,`${side}_shoulder`]);
    for (const name of upper) upperGroup.add(name);
    const handW=weightOf(hand), distalW=weightOf(distal), upperW=weightOf(upper);
    const progress=progressFor(['arm','elbow','hand'].map(part=>point(`${side}_${part}`)));
    for (let i=0; i<count; i+=1) {
      if (handW[i]>=DOMINANCE || (distalW[i]>=DOMINANCE &&
        progress(asset.positions[3*i],asset.positions[3*i+1],asset.positions[3*i+2])>sleeve+1e-8)) allowed[i]=0;
    }
    for (let i=0; i<asset.indices.length; i+=3) {
      const [a,b,c]=[asset.indices[i],asset.indices[i+1],asset.indices[i+2]];
      if ((upperW[a]+upperW[b]+upperW[c])/3>=DOMINANCE) sleeveFaces[i/3]=1;
    }
  }
  const hipY=point('hips')[1], waistSpan=point('spine_1')[1]-hipY;
  if (waistSpan<=1e-8) throw new Error('Sport pattern requires a nondegenerate upright hips/spine bind span');
  // Same bind waist overlap as Python; no pose-corrective source selection.
  const teeHem=hipY+0.45*waistSpan, shortsWaist=hipY+0.82*waistSpan;
  const torso=weightOf(new Set(['hips','spine_1','spine_2','spine_3','left_shoulder','right_shoulder']));
  const upperWeight=weightOf(upperGroup), bottomAllowed=new Uint8Array(count);
  for (let i=0; i<count; i+=1) {
    bottomAllowed[i]=asset.masks.skin[i] && !asset.masks.head[i] && upperWeight[i]<DOMINANCE ? 1 : 0;
  }
  for (const side of ['left','right']) {
    const a=point(`${side}_leg`), b=point(`${side}_knee`);
    const span=b.map((v,k)=>v-a[k]) as Vec;
    const lengthSq=span.reduce((sum,v)=>sum+v*v,0);
    if (lengthSq<1e-16) throw new Error('Sport shorts require nondegenerate thigh bind joints');
    const lower=weightOf(new Set(['leg','knee','foot','toe_base'].map(part=>`${side}_${part}`)));
    for (let i=0; i<count; i+=1) {
      const progress=((asset.positions[3*i]-a[0])*span[0]+(asset.positions[3*i+1]-a[1])*span[1]+(asset.positions[3*i+2]-a[2])*span[2])/lengthSq;
      if (lower[i]>=DOMINANCE && progress>0.8+1e-8) bottomAllowed[i]=0;
    }
  }
  const lowerTorso=weightOf(new Set(['hips','spine_1','left_leg','right_leg','left_knee','right_knee']));
  const top=new Uint8Array(sleeveFaces.length),bottom=new Uint8Array(sleeveFaces.length);
  for (let i=0; i<asset.indices.length; i+=3) {
    const [a,b,c]=[asset.indices[i],asset.indices[i+1],asset.indices[i+2]];
    const y=(asset.positions[3*a+1]+asset.positions[3*b+1]+asset.positions[3*c+1])/3;
    const torsoFace=(torso[a]+torso[b]+torso[c])/3>=DOMINANCE && y>teeHem;
    if ((torsoFace || sleeveFaces[i/3]) && allowed[a] && allowed[b] && allowed[c]) top[i/3]=1;
    if (y<shortsWaist && (lowerTorso[a]+lowerTorso[b]+lowerTorso[c])/3>=DOMINANCE &&
        bottomAllowed[a] && bottomAllowed[b] && bottomAllowed[c]) bottom[i/3]=1;
  }
  return {top,bottom};
}
