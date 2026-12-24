/** Surface-bound groom: same neutral scalp profile, sampling and clumps as Python. */
import spec from '../../../../schema/hair-groom.json';
import { neutralJointBind, type GnmAsset } from '../gnm/load';

type Vec = [number, number, number];
export interface HairGroom {
  positions: Float32Array;
  indices: Uint32Array;
  sources: Int32Array;
  tip: Float32Array;
  guideCount: number;
}

const smooth = (value: number): number => {
  const u = Math.min(1, Math.max(0, value));
  return u * u * (3 - 2 * u);
};
const hash = (id: number, salt = 0): number => Math.imul(id + salt, 2654435761) >>> 0;
const dot = (a: Vec, b: Vec): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: Vec, b: Vec): Vec => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
const subtract = (a: Vec, b: Vec): Vec => [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
const unit = (v: Vec, fallback: Vec): Vec => {
  const norm = Math.hypot(...v);
  return norm > 1e-10 ? v.map(x => x / norm) as Vec : fallback;
};
const point = (p: ArrayLike<number>, i: number): Vec => [p[3*i], p[3*i+1], p[3*i+2]];
function projected(v: Vec, n: Vec): Vec {
  const d = dot(v, n);
  return v.map((x, i) => x - d*n[i]) as Vec;
}

export function buildHairGroom(asset: GnmAsset, rest: Float32Array, style: string, density = 1, lengthM?: number): HairGroom {
  const p = asset.positions, count = p.length / 3;
  if (rest.length !== p.length || !rest.every(Number.isFinite) || !Number.isFinite(density)) throw new Error('Invalid groom rest surface or density');
  if(lengthM!==undefined&&(!Number.isFinite(lengthM)||lengthM<spec.native.length_min_m||lengthM>spec.native.length_max_m)) throw new Error('Invalid groom nominal length');
  const names = asset.manifest.jointNames;
  const hd = names.indexOf('head'), le = names.indexOf('left_eye'), re = names.indexOf('right_eye');
  if (Math.min(hd, le, re) < 0) throw new Error('Hair groom needs the head and eye joints');
  const bind = neutralJointBind(asset);
  const hb = point(bind, hd), left = point(bind, le), right = point(bind, re);
  const eye = left.map((v, i) => (v + right[i]) / 2) as Vec;
  const admitted = new Uint8Array(count), front = new Float64Array(count), cut = new Float64Array(count);
  let crown = -Infinity, width = 0;
  for (let i = 0; i < count; i++) {
    let weight = 0;
    for (let k = 0; k < 4; k++) if (asset.skinIndex[4*i+k] === hd) weight += asset.skinWeight[4*i+k];
    if (asset.masks.head[i] && asset.masks.skin[i] && weight >= spec.root_weight_min) {
      admitted[i] = 1;
      crown = Math.max(crown, p[i*3+1]);
      width = Math.max(width, Math.abs(p[i*3] - hb[0]));
    }
  }
  const span = crown - eye[1], forwardSpan = eye[2] - hb[2];
  if (!Number.isFinite(span) || Math.min(span, forwardSpan, width) <= 1e-8) throw new Error('Invalid neutral scalp reference geometry');
  const temple = eye[1] - spec.temple_drop_fraction * span;
  for (let i = 0; i < count; i++) {
    if (!admitted[i]) continue;
    const [x,y,z] = point(p,i);
    const f = smooth((z-hb[2])/forwardSpan);
    const rear = smooth((hb[2]-z)/(spec.rear_span_fraction*span));
    front[i] = f;
    cut[i] = temple - (temple - (hb[1]+spec.rear_raise_fraction*span))*rear + (spec.front_rise_fraction+spec.temple_drop_fraction)*span*f;
    if (!(y > cut[i]) || (Math.abs(x-hb[0]) > width*spec.ear_width_fraction && y < eye[1]+spec.ear_rise_fraction*span)) admitted[i] = 0;
  }
  const globalFaces: number[] = [], used = new Set<number>();
  for (let i=0; i<asset.indices.length; i+=3) {
    const a=asset.indices[i], b=asset.indices[i+1], c=asset.indices[i+2];
    if (!admitted[a] || !admitted[b] || !admitted[c]) continue;
    globalFaces.push(a,b,c); used.add(a); used.add(b); used.add(c);
  }
  if (!globalFaces.length) throw new Error('Hair groom has no connected scalp triangles');
  const cap = [...used].sort((a,b)=>a-b);
  const map = new Int32Array(count).fill(-1);
  cap.forEach((id,i)=>map[id]=i);
  const faces = globalFaces.map(id=>map[id]);
  const cells = new Map<string,number>();
  for (const id of cap) {
    const key=point(p,id).map((x,i)=>Math.floor((x-hb[i])/spec.root_spacing_m)).join(',');
    const previous=cells.get(key);
    if (previous===undefined || hash(id,131)<hash(previous,131) || (hash(id,131)===hash(previous,131)&&id<previous)) cells.set(key,id);
  }
  const allRoots = [...cells.values()].sort((a,b)=>hash(a)-hash(b)||a-b);
  const d = Math.min(1,Math.max(spec.density_floor,density));
  const roots=allRoots.slice(0,Math.max(1,Math.floor(allRoots.length*d+.5)));
  const profile=Object.prototype.hasOwnProperty.call(spec.styles,style)
    ? spec.styles[style as keyof typeof spec.styles] : spec.styles.short_textured;

  const acc=cap.map(()=>[0,0,0] as Vec);
  const faceNormals: Vec[]=[];
  for(let i=0;i<globalFaces.length;i+=3){
    const a=point(rest,globalFaces[i]), b=point(rest,globalFaces[i+1]), c=point(rest,globalFaces[i+2]);
    faceNormals.push(cross(subtract(b,a),subtract(c,a)));
  }
  for(let corner=0;corner<3;corner++) for(let i=0;i<faceNormals.length;i++){
    const sum=acc[faces[3*i+corner]], f=faceNormals[i];
    for(let j=0;j<3;j++) sum[j]+=f[j];
  }
  const normals=cap.map((id,i)=>{
    const f=unit(point(asset.normals,id),[0,1,0]), n=unit(acc[i],f);
    return dot(n,f)<0 ? n.map(x=>-x) as Vec : n;
  });
  const positions:number[]=[], sources:number[]=[], tip:number[]=[], indices=[...faces];
  cap.forEach((id,i)=>{
    const pos=point(rest,id), n=normals[i];
    positions.push(...pos.map((x,j)=>x+n[j]*profile.cap_lift));sources.push(id);tip.push(0);
  });

  const rings=spec.rings,sides=spec.sides,stride=rings*sides;
  for(const id of roots){
    const n=normals[map[id]], f=front[id];
    const r1=hash(id,17)/4294967296, r2=hash(id,83)/4294967296;
    const rear=smooth((hb[2]-p[3*id+2])/(spec.rear_span_fraction*span));
    const flow:Vec=[.22+(r1-.5)*.08,.78*f-.98*rear-.15*(1-f-rear),-1+.87*rear];
    const tangent=unit(projected(flow,n),unit(projected([0,0,-1],n),unit(projected([1,0,0],n),[0,1,0])));
    const sideAxis=unit(cross(n,tangent),[1,0,0]);
    const edge=.34+.66*smooth((p[3*id+1]-cut[id])/(.20*span));
    const nominal=.5*(profile.length[0]+profile.length[1]);
    const scale=lengthM===undefined?1:lengthM/nominal;
    const length=(profile.length[0]+r1*(profile.length[1]-profile.length[0]))*edge*(1-(1-profile.front_length_scale)*f)*scale;
    const lift=profile.lift[0]+r2*(profile.lift[1]-profile.lift[0]);
    const radius=spec.root_radius_m[0]+r2*(spec.root_radius_m[1]-spec.root_radius_m[0]);
    const root=point(rest,id).map((x,j)=>x+n[j]*(profile.cap_lift-spec.root_embed_m)) as Vec;
    const start= sources.length;
    for(let row=0;row<rings;row++){
      const u=row/(rings-1);
      // Lightweight clump proxy: length is responsive but not the offline
      // surface-contact/native strand solver. The UI explicitly labels it.
      const fall=lengthM===undefined?0:smooth((length-.035)/.065)*smooth(u);
      const center=root.map((x,j)=>x+tangent[j]*length*u*(1-.35*fall)
        +n[j]*(lift*Math.sin(Math.PI*.65*u)-profile.bend*length*u*u)
        +sideAxis[j]*length*.06*(r2-.5)*Math.sin(Math.PI*u)
        -(j===1?.65*length*u*fall:0));
      const taper=radius*(1-smooth(u)*(1-spec.tip_radius_fraction));
      for(let j=0;j<sides;j++){
        const angle=2*Math.PI*j/sides;
        positions.push(...center.map((x,i)=>x+(sideAxis[i]*Math.cos(angle)+n[i]*Math.sin(angle)*spec.normal_radius_ratio)*taper));
        sources.push(id);tip.push(u*u*Math.min(1,length/.08));
      }
    }
    for(let row=0;row<rings-1;row++) for(let j=0;j<sides;j++){
      const a=start+row*sides+j,b=start+row*sides+(j+1)%sides;
      const c=start+(row+1)*sides+j,e=start+(row+1)*sides+(j+1)%sides;
      indices.push(a,b,c,b,e,c);
    }
    if(sources.length!==start+stride) throw new Error('Invalid groom clump layout');
  }
  return {positions:Float32Array.from(positions),indices:Uint32Array.from(indices),sources:Int32Array.from(sources),tip:Float32Array.from(tip),guideCount:roots.length};
}

export function applyGroomWind(positions: Float32Array, force: Vec, time:number, turbulence:number, tip:Float32Array): Float32Array {
  if (force.length!==3 || !force.every(Number.isFinite) || tip.length!==positions.length/3 || !tip.every(v=>Number.isFinite(v) && v>=0 && v<=1) || !Number.isFinite(time) || !Number.isFinite(turbulence)) throw new Error('Invalid hair wind input');
  const out=positions.slice();
  for(let i=0;i<tip.length;i++){
    const k=3*i, w=tip[i];
    if (w===0) continue;
    const ripple=Math.sin(positions[k]*9+positions[k+1]*6+positions[k+2]*7+time*5.2)*turbulence;
    out[k]+=(force[0]*.018+ripple*.004)*w;
    out[k+1]+=(force[1]*.018+Math.abs(ripple)*.0015)*w;
    out[k+2]+=(force[2]*.018+ripple*.003)*w;
  }
  return out;
}


/** Dielectric groom surface; same wetness interpolation as Python. */
export function groomSurface(wetness: number) {
  if (!Number.isFinite(wetness)) throw new Error('Invalid groom wetness');
  const w=Math.min(1,Math.max(0,wetness)), s=spec.surface;
  const lerp=(v:number[])=>v[0]+w*(v[1]-v[0]);
  return {roughness:lerp(s.roughness),specular:lerp(s.specular),coat:lerp(s.coat),coatRoughness:s.coat_roughness};
}
