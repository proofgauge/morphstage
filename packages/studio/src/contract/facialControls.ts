import spec from '../../../../schema/facial-groom-profiles.json';
/** Explicit experimental face-groom controls; legacy scenes remain unchanged. */
export const FACIAL_REGIONS=['brows','jaw','mustache'] as const;
export type FacialRegion=typeof FACIAL_REGIONS[number];
export type FacialDetail='legacy'|'native_strands';
export const FACIAL_PROFILES={
  brows:{...spec.regions.brows,label:'Eyebrows / 眉',previewMax:240,previewHalfWidth:.00011},
  jaw:{...spec.regions.jaw,label:'Beard (jaw) / 顎ひげ',previewMax:900,previewHalfWidth:.00017},
  mustache:{...spec.regions.mustache,label:'Moustache / 口ひげ',previewMax:180,previewHalfWidth:.00017},
} as const;
export interface FacialRegionFields {present?:boolean; density?:number; length_m?:number; color?:string;}
export interface FacialControlFields {
  facial_groom_detail?:FacialDetail;
  facial_brows?:FacialRegionFields;
  facial_jaw?:FacialRegionFields;
  facial_mustache?:FacialRegionFields;
}
export interface FacialRegionControl {present:boolean; density:number; length_m:number; color:string;}
export interface FacialControls {detail:FacialDetail; regions:Record<FacialRegion,FacialRegionControl>;}
const field=(region:FacialRegion):'facial_brows'|'facial_jaw'|'facial_mustache'=>`facial_${region}`;

function regionControl(value:FacialRegionFields|undefined,region:FacialRegion):FacialRegionControl{
  if(value!==undefined&&(value===null||typeof value!=='object'||Array.isArray(value))) throw new Error(field(region)+' must be an object');
  if(value&&Object.keys(value).some(key=>!['present','density','length_m','color'].includes(key))) throw new Error(field(region)+' has unsupported fields');
  const present=value?.present===undefined?spec.default_present:value.present;
  const density=value?.density===undefined?spec.default_density:value.density;
  const length_m=value?.length_m===undefined?FACIAL_PROFILES[region].length:value.length_m;
  const color=value?.color===undefined?spec.default_color:value.color;
  if(typeof present!=='boolean') throw new Error(field(region)+'.present must be a boolean');
  if(typeof density!=='number'||!Number.isFinite(density)||density<0||density>1) throw new Error(field(region)+'.density must be a finite number in [0,1]');
  if(typeof length_m!=='number'||!Number.isFinite(length_m)||length_m<FACIAL_PROFILES[region].minimum||length_m>FACIAL_PROFILES[region].maximum) throw new Error(field(region)+'.length_m outside facial region length range');
  if(typeof color!=='string'||!/^#[0-9a-f]{6}$/i.test(color)) throw new Error(field(region)+'.color must be #rrggbb');
  return {present,density,length_m,color:color.toLowerCase()};
}
export function resolveFacialControls(ch:FacialControlFields):FacialControls{
  const detail=ch.facial_groom_detail===undefined?'legacy':ch.facial_groom_detail;
  if(detail!=='legacy'&&detail!=='native_strands') throw new Error('facial_groom_detail must be legacy or native_strands');
  return {detail,regions:{
    brows:regionControl(ch.facial_brows,'brows'),
    jaw:regionControl(ch.facial_jaw,'jaw'),
    mustache:regionControl(ch.facial_mustache,'mustache'),
  }};
}
export function facialRegionActive(controls:FacialControls,region:FacialRegion):boolean{
  return controls.detail==='native_strands'&&controls.regions[region].present&&controls.regions[region].density>0;
}
export function validateFacialRender(controls:FacialControls,render:{engine?:string;format?:string}):void{
  if(FACIAL_REGIONS.some(r=>facialRegionActive(controls,r))&&(render.engine!=='cycles'||!['mp4','png_seq'].includes(render.format??''))) throw new Error('Native facial groom requests require offline Cycles PNG sequence or MP4; Studio is preview only, GLB is body-only');
}
/** A cast member replaces a whole authored region object, not individual nested keys. */
export function inheritFacialFields(primary:FacialControlFields,member:FacialControlFields):FacialControlFields{
  return {
    facial_groom_detail:member.facial_groom_detail===undefined?primary.facial_groom_detail:member.facial_groom_detail,
    facial_brows:member.facial_brows===undefined?primary.facial_brows:member.facial_brows,
    facial_jaw:member.facial_jaw===undefined?primary.facial_jaw:member.facial_jaw,
    facial_mustache:member.facial_mustache===undefined?primary.facial_mustache:member.facial_mustache,
  };
}
export function facialControlFields(controls:FacialControls):FacialControlFields{
  return {facial_groom_detail:controls.detail,facial_brows:controls.regions.brows,facial_jaw:controls.regions.jaw,facial_mustache:controls.regions.mustache};
}
export function facialControlPatch(region:FacialRegion,value:FacialRegionControl):FacialControlFields{
  return {[field(region)]:value};
}
export function facialPreviewKey(controls:FacialControls):string{return JSON.stringify(controls);}
