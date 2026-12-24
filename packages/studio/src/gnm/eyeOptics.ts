import spec from '../../../../schema/eye-optical-boundary.json' with { type: 'json' };

export const EYE_OPTICS_SPEC = spec;
export const EYE_OPTICS_DIRS = 'eyeOpticalDirs';
export const EYE_OPTICS_ANGLES = 'eyeOpticalAngles';
export interface EyeOptics { directions: Float32Array; angles: Float32Array }

export function opticalCosEdges(angles: Float32Array): Float32Array {
  const w = spec.transitionDegrees;
  if (angles.length !== 2 || !angles.every(Number.isFinite)
      || !(w < angles[0] && angles[0]+2*w < angles[1] && angles[1] < 180-w)) {
    throw new Error('Invalid optical boundary angles');
  }
  const edges = Float32Array.from(Array.from(angles).flatMap(a => [
    Math.cos((a+w)*Math.PI/180), Math.cos((a-w)*Math.PI/180),
  ]));
  if (!(edges[0] < edges[1] && edges[2] < edges[3])) throw new Error('Collapsed optical transition');
  return edges;
}

function weight(z: number, lo: number, hi: number): number {
  const t=Math.min(1,Math.max(0,(z-lo)/(hi-lo)));
  return t*t*t*(t*(6*t-15)+10);
}

export function opticalWeights(x: number,y: number,z: number,edges: Float32Array): [number,number,number] {
  const n=Math.hypot(x,y,z);
  if (!Number.isFinite(n) || n<=1e-8) throw new Error('Invalid optical interpolation vector');
  z/=n;
  const p=weight(z,edges[0],edges[1]), i=weight(z,edges[2],edges[3]);
  return [(1-p)*(1-i),(1-p)*i,p];
}

export async function validateEyeOptics(
  directions: Float32Array, angles: Float32Array, masks: Record<string,Uint8Array>,
  parts: Record<string,Uint32Array>, sourceHash: string | undefined,
): Promise<EyeOptics> {
  if (sourceHash!==spec.sourceWeightsSha256) throw new Error('Optical extension requires pinned official Body 4.0');
  const maskBytes=new Uint8Array(spec.vertexCount*spec.maskOrder.length);
  for (const [i,key] of spec.maskOrder.entries()) {
    const raw=masks[key];
    if (!(raw instanceof Uint8Array) || raw.length!==spec.vertexCount || raw.some(x=>x>1)) {
      throw new Error('Invalid optical source mask');
    }
    maskBytes.set(raw,i*spec.vertexCount);
  }
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',maskBytes)))
    .map(v=>v.toString(16).padStart(2,'0')).join('');
  if (hash!==spec.maskSha256) throw new Error('Optical source mask digest does not match official groups');
  const edges=opticalCosEdges(angles);
  if (directions.length!==3*spec.eyeCount || directions.some(x=>!Number.isFinite(x)||Math.abs(x)>1)) {
    throw new Error('Invalid optical direction layout');
  }
  const lookup=new Int32Array(spec.vertexCount).fill(-1);
  let j=0,pmax=-Infinity,rmin=Infinity,rmax=-Infinity,smin=Infinity;
  for(let i=0;i<spec.vertexCount;i++){
    if(!masks.eye[i])continue;
    if(j>=spec.eyeCount)throw new Error('Too many optical rows');
    lookup[i]=j;
    const x=directions[3*j],y=directions[3*j+1],z=directions[3*j+2];
    if(Math.abs(Math.hypot(x,y,z)-1)>spec.unitTolerance) throw new Error('Invalid optical unit vector');
    const [s,iris,p]=opticalWeights(x,y,z,edges);
    const deg=Math.acos(Math.min(1,Math.max(-1,z/Math.hypot(x,y,z))))*180/Math.PI;
    if(masks.pupil[i])pmax=Math.max(pmax,deg);
    else if(masks.iris[i]){rmin=Math.min(rmin,deg);rmax=Math.max(rmax,deg);}
    else smin=Math.min(smin,deg);
    if(s!==Number(!masks.iris[i])||iris!==Number(!!masks.iris[i]&&!masks.pupil[i])||p!==Number(!!masks.pupil[i])) {
      throw new Error('Optical transition does not preserve every source vertex label');
    }
    j++;
  }
  if(j!==spec.eyeCount)throw new Error('Missing optical rows');
  const midpoints=[(pmax+rmin)*.5,(rmax+smin)*.5];
  if(midpoints.some((v,i)=>!Number.isFinite(v)||Math.abs(v-angles[i])>spec.midpointToleranceDegrees))
    throw new Error('Optical angles do not match source angular midpoint');
  for (const name of ['eye','cornea','skin','teeth','tongue']) {
    const idx=parts[name];
    if (!(idx instanceof Uint32Array)||idx.length%3||idx.some(x=>x>=spec.vertexCount)) throw new Error('Invalid optical indices');
    if(name==='eye'||name==='cornea'){
      const used=new Uint8Array(spec.vertexCount);
      for(const i of idx) used[i]=1;
      if(used.some((x,i)=>x!==masks[name][i]))throw new Error('Optical masks and rendered part geometry disagree');
    }else if(idx.some(i=>!!(masks.eye[i]||masks.cornea[i])))throw new Error('Optical geometry overlaps other rendered parts');
  }
  const dot=(a:number,b:number)=>directions[3*a]*directions[3*b]+directions[3*a+1]*directions[3*b+1]+directions[3*a+2]*directions[3*b+2];
  const idx=parts.eye;
  for(let k=0;k<idx.length;k+=3){
    const a=lookup[idx[k]],b=lookup[idx[k+1]],c=lookup[idx[k+2]];
    if(Math.min(dot(a,b),dot(a,c),dot(b,c))<=0)throw new Error('Unsafe optical interpolation triangle');
  }
  return {directions,angles};
}

export function expandedEyeDirections(optics: EyeOptics,eye:Uint8Array):Float32Array {
  const full=new Float32Array(eye.length*3);
  let j=0;
  for(let i=0;i<eye.length;i++)if(eye[i]){
    full.set(optics.directions.subarray(3*j,3*j+3),3*i);j++;
  }
  if(3*j!==optics.directions.length)throw new Error('Optical expansion row mismatch');
  return full;
}
