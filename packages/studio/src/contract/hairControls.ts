import spec from '../../../../schema/hair-groom.json';

export type HairDetail = 'legacy' | 'native_strands';
export interface HairControls {
  detail: HairDetail;
  present: boolean;
  density: number;
  lengthM?: number;
}

export interface HairControlFields {
  hair_detail?: HairDetail;
  hair_present?: boolean;
  hair_density?: number;
  hair_length_m?: number;
}

export function resolveHairControls(ch: HairControlFields): HairControls {
  const detail=ch.hair_detail===undefined?'legacy':ch.hair_detail;
  const present=ch.hair_present===undefined?true:ch.hair_present;
  const density=ch.hair_density===undefined?1:ch.hair_density;
  const lengthM=ch.hair_length_m;
  if(detail!=='legacy'&&detail!==spec.native.detail) throw new Error('hair_detail must be legacy or native_strands');
  if(typeof present!=='boolean') throw new Error('hair_present must be a boolean');
  if(typeof density!=='number'||!Number.isFinite(density)||density<0||density>1) throw new Error('hair_density must be a finite number in [0,1]');
  if(lengthM!==undefined){
    if(typeof lengthM!=='number'||!Number.isFinite(lengthM)||lengthM<spec.native.length_min_m||lengthM>spec.native.length_max_m) throw new Error('hair_length_m must be a finite 0.01–0.30 metre length');
    if(detail==='legacy') throw new Error('hair_length_m requires native_strands detail');
  }
  return {detail,present,density,lengthM};
}

export function nativeRenderAllowed(render:{engine?:string;format?:string}):boolean {
  return render.engine==='cycles'&&(render.format==='mp4'||render.format==='png_seq');
}
export function validateHairRender(controls:HairControls,render:{engine?:string;format?:string}) {
  if(controls.present&&controls.detail==='native_strands'&&!nativeRenderAllowed(render)) throw new Error('native_strands requires offline Cycles PNG sequence or MP4 rendering; GLB/FBX and Eevee do not include it');
}
export function nativeStrandCount(controls:HairControls):number {
  return controls.present&&controls.detail==='native_strands'
    ? Math.floor(spec.native.count*Math.max(spec.density_floor,controls.density)+.5) : 0;
}

export function presetHairLength(style:string):number {
  const profile=Object.prototype.hasOwnProperty.call(spec.styles,style)
    ? spec.styles[style as keyof typeof spec.styles] : spec.styles.short_textured;
  return .5*(profile.length[0]+profile.length[1]);
}
export const HAIR_LENGTH_MIN_M=spec.native.length_min_m;
export const HAIR_LENGTH_MAX_M=spec.native.length_max_m;
