/** Bounded, deterministic, visibly labelled face-groom guide ribbons, not native curves. */
import groupspec from '../../../../schema/facial-groom-groups.json';
import {neutralJointBind,type GnmAsset} from '../gnm/load';
import {FACIAL_PROFILES,FACIAL_REGIONS,type FacialRegion,type FacialRegionControl} from '../contract/facialControls';

type Vec=[number,number,number];
type Tri=[number,number,number];
interface Root {tri:Tri; bary:Vec; u:number; v:number;}
export interface FaceRegionBinding {region:FacialRegion; roots:Root[]; requestedFull:number;}
export type FacePreviewBinding=Record<FacialRegion,FaceRegionBinding>;
export interface FacePreviewMesh {positions:Float32Array; indices:Uint32Array; roots:Float32Array; count:number;}
const get=(v:Float32Array,i:number):Vec=>[v[3*i],v[3*i+1],v[3*i+2]];
const sub=(a:Vec,b:Vec):Vec=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const add=(a:Vec,b:Vec):Vec=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
const mul=(a:Vec,k:number):Vec=>[a[0]*k,a[1]*k,a[2]*k];
const dot=(a:Vec,b:Vec)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a:Vec,b:Vec):Vec=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=(a:Vec)=>Math.hypot(...a);
function unit(a:Vec):Vec{const n=norm(a);if(!Number.isFinite(n)||n<1e-12)throw new Error('Degenerate facial preview surface');return mul(a,1/n);}
function sample(points:Float32Array,tri:Tri,bary:Vec):Vec{return add(add(mul(get(points,tri[0]),bary[0]),mul(get(points,tri[1]),bary[1])),mul(get(points,tri[2]),bary[2]));}
function basis(points:Float32Array,normals:Float32Array,tri:Tri,bary:Vec){
  const a=get(points,tri[0]),e=sub(get(points,tri[1]),a),f=sub(get(points,tri[2]),a);
  const u=unit(e);let n=unit(cross(e,f));
  if(dot(n,sample(normals,tri,bary))<0)n=mul(n,-1);
  return {u,n,v:unit(cross(n,u))};
}
function random(i:number,salt:number):number{
  let x=(i+salt)>>>0;x=Math.imul(x^(x>>>16),0x7feb352d);x=Math.imul(x^(x>>>15),0x846ca68b);return ((x^(x>>>16))>>>0)/4294967296;
}
export function hasFacialPreviewPack(asset:GnmAsset):boolean{
  const g=asset.facialGroomGroups;
  if(!g)return false;
  return asset.manifest.sourceWeightsSha256===groupspec.sourceWeightsSha256&&
    Array.isArray(asset.manifest.facialGroomGroups)&&asset.manifest.facialGroomGroups.length===groupspec.groups.length&&
    groupspec.groups.every((name,i)=>asset.manifest.facialGroomGroups?.[i]===name&&g[name] instanceof Uint8Array&&g[name].length===asset.manifest.vertexCount);
}

/** Mirror the verified neutral facial-region exclusions; never guess from aggregate anatomy.brow. */
export function facialPreviewMasks(asset:GnmAsset):Record<FacialRegion,Uint8Array>{
  if(!hasFacialPreviewPack(asset)) throw new Error('Optional verified facial semantic pack is unavailable');
  const groups=asset.facialGroomGroups!;
  const p=asset.positions,n=asset.normals,count=asset.manifest.vertexCount;
  if(groupspec.groups.some(name=>groups[name].some(v=>v>1)||!groups[name].some(v=>v===1))) throw new Error('Invalid facial semantic mask');
  const names=asset.manifest.jointNames,head=names.indexOf('head'),left=names.indexOf('left_eye'),right=names.indexOf('right_eye');
  if([head,left,right].some(i=>i<0)||p.length!==count*3||n.length!==p.length||asset.masks.skin?.length!==count||asset.masks.head?.length!==count)throw new Error('Invalid facial preview landmarks');
  const bind=neutralJointBind(asset),le=get(bind,left),re=get(bind,right),eye=mul(add(le,re),.5);
  const base=new Uint8Array(count);let top=-Infinity;
  for(let i=0;i<count;i++){
    let w=0;for(let j=0;j<4;j++)if(asset.skinIndex[4*i+j]===head)w+=asset.skinWeight[4*i+j];
    if(asset.masks.skin[i]&&asset.masks.head[i]&&w>=.75){base[i]=1;top=Math.max(top,p[3*i+1]);}
  }
  const span=top-eye[1];
  if(!Number.isFinite(span)||span<=0)throw new Error('Invalid neutral face span');
  const any=(i:number,...keys:string[])=>keys.some(k=>groups[k][i]===1);
  const brows=new Uint8Array(count),jaw=new Uint8Array(count),mustache=new Uint8Array(count);
  for(let i=0;i<count;i++){
    if(!base[i])continue;
    const [x,y]=get(p,i),nz=n[3*i+2];
    const eyeExcluded=any(i,'left_orbital_region','right_orbital_region','middle_brow_region','eyes','eye_sockets');
    if(!eyeExcluded&&y>eye[1]+.1347*span&&y<eye[1]+.2693*span&&nz>.2&&
      ((groups.left_brow_region[i]&&Math.abs(x-le[0])<.3078*span)||(groups.right_brow_region[i]&&Math.abs(x-re[0])<.3078*span)))brows[i]=1;
    const faceExcluded=any(i,'upper_lip','lower_lip','mouth_sock','nose_region','left_orbital_region','right_orbital_region','left_infraorbital_region','right_infraorbital_region','eyes','eye_sockets','ears');
    if(faceExcluded)continue;
    if(groups.upper_lip_region[i]&&nz>.1&&y<eye[1]-.4328*span&&y>eye[1]-.6733*span)mustache[i]=1;
    const medial=any(i,'left_cheek_region','right_cheek_region')&&Math.abs(x-eye[0])<.44*span&&y>eye[1]-.70*span;
    if(!mustache[i]&&!medial&&!groups.lower_lip_region[i]&&nz>-.15&&y<eye[1]-.4617*span&&any(i,'chin_region','left_cheek_region','right_cheek_region','left_parotid_region','right_parotid_region'))jaw[i]=1;
  }
  return {brows,jaw,mustache};
}
function flow(region:FacialRegion,p:Vec,center:Vec):Vec{
  const side=p[0]>center[0]?1:-1;
  const d=Math.max(0,Math.min(1,Math.abs(p[0]-center[0])/.058)),q=d*d*(3-2*d);
  return region==='brows'?[side*(.45+.65*q),.78-.60*q,.05]:region==='mustache'?[side*.9,-.08,.2]:[side*.08,-1,.18];
}
/** Fixed neutral roots sampled on admitted triangles; actual output is capped guide ribbons. */
export function bindFacialPreview(asset:GnmAsset):FacePreviewBinding{
  const masks=facialPreviewMasks(asset),names=asset.manifest.jointNames,p=asset.positions;
  const bind=neutralJointBind(asset);
  const center=mul(add(get(bind,names.indexOf('left_eye')),get(bind,names.indexOf('right_eye'))),.5);
  const result={} as FacePreviewBinding;
  for(const region of FACIAL_REGIONS){
    const faces:Tri[]=[],cdf:number[]=[];let total=0;
    for(let i=0;i<asset.indices.length;i+=3){
      const a:Tri=[asset.indices[i],asset.indices[i+1],asset.indices[i+2]];
      if(!a.every(v=>masks[region][v]===1))continue;
      const area=.5*norm(cross(sub(get(p,a[1]),get(p,a[0])),sub(get(p,a[2]),get(p,a[0]))));
      if(!Number.isFinite(area)||area<=1e-12)throw new Error('Degenerate facial preview source triangle');
      faces.push(a);total+=area;cdf.push(total);
    }
    const requestedFull=Math.floor(total*10000*FACIAL_PROFILES[region].densityCm2+.5);
    if(requestedFull<1||requestedFull>20000)throw new Error('Facial region has no admitted preview triangles or exceeds strand budget');
    const count=Math.min(requestedFull,FACIAL_PROFILES[region].previewMax);
    const roots:Root[]=[];
    for(let i=0,face=0;i<count;i++){
      const area=((i+random(i,0x91a5d8ab))/count)*total;
      while(face+1<cdf.length&&cdf[face]<=area)face++;
      const tri=faces[face],r=Math.sqrt(random(i,0xb3e4a28a)),t=random(i,0x165667b1);
      const bary:Vec=[1-r,r*(1-t),r*t];
      const b=basis(p,asset.normals,tri,bary),f=flow(region,sample(p,tri,bary),center);
      roots.push({tri,bary,u:dot(f,b.u),v:dot(f,b.v)});
    }
    // Preserve spatial coverage as density changes by using a fixed shuffled prefix.
    const ranked=roots.map((root,i)=>({root,i,k:random(i,0x4172b4e3)})).sort((a,b)=>a.k-b.k||a.i-b.i);
    result[region]={region,requestedFull,roots:ranked.map(item=>item.root)};
  }
  return result;
}
export function requestedFacialCount(binding:FaceRegionBinding,c:FacialRegionControl):number{
  if(!c.present||c.density===0)return 0;
  return Math.max(1,Math.floor(binding.requestedFull*c.density+.5));
}
export function buildFacialPreview(binding:FaceRegionBinding,posed:Float32Array,normals:Float32Array,c:FacialRegionControl):FacePreviewMesh{
  const profile=FACIAL_PROFILES[binding.region];
  if(!Number.isFinite(c.density)||c.density<0||c.density>1||!Number.isFinite(c.length_m)||c.length_m<profile.minimum||c.length_m>profile.maximum)throw new Error('Invalid facial preview controls');
  const count=!c.present||c.density===0?0:Math.max(1,Math.floor(binding.roots.length*c.density+.5));
  const positions=new Float32Array(count*6*3),indices=new Uint32Array(count*12),roots=new Float32Array(count*3);
  for(let i=0;i<count;i++){
    const src=binding.roots[i],b=basis(posed,normals,src.tri,src.bary);
    const root=sample(posed,src.tri,src.bary),tan=unit(add(mul(b.u,src.u),mul(b.v,src.v)));
    roots.set(root,i*3);
    const side=unit(cross(tan,b.n)),length=c.length_m*(.9+.2*random(i,0x9e3779b9));
    for(let j=0;j<3;j++){
      const t=j/2;
      let path=add(add(root,mul(tan,length*t)),mul(b.n,length*(.11*t+.06*t*t)));
      if(binding.region==='jaw'&&length>.008){
        const fall=Math.max(0,Math.min(1,(length*t-.008)/.025));
        path=add(add(root,mul(tan,length*t*(1-.7*fall))),add([0,-length*t*.7*fall,0],mul(b.n,length*t*.17)));
      }
      const w=profile.previewHalfWidth*(1-.85*t),at=(i*6+j*2)*3;
      positions.set(add(path,mul(side,w)),at);positions.set(add(path,mul(side,-w)),at+3);
    }
    const v=i*6;indices.set([v,v+1,v+2,v+1,v+3,v+2,v+2,v+3,v+4,v+3,v+5,v+4],i*12);
  }
  if(!positions.every(Number.isFinite)||!roots.every(Number.isFinite))throw new Error('Invalid posed facial preview');
  return {positions,indices,roots,count};
}
