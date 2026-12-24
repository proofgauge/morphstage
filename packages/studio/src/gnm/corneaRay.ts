/**
 * Exact positive radial ray intersections with conservative spherical-cap
 * culling. Same contract as blender/lib/cornea_ray.py. No approximated
 * sphere radius or texture trick. Intended for the experimental solver.
 */
const BARY_EPS = 1e-8;
const DET_EPS = 1e-12;
type Vec = [number, number, number];

const dot = (a: Vec, b: Vec) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const sub = (a: Vec, b: Vec): Vec => [a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const cross = (a: Vec, b: Vec): Vec => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm = (a: Vec) => Math.hypot(a[0],a[1],a[2]);
const scale = (a: Vec, s: number): Vec => [a[0]*s,a[1]*s,a[2]*s];
const read = (a: ArrayLike<number>, i: number): Vec => [a[i],a[i+1],a[i+2]];
const finite = (v: Vec) => v.every(Number.isFinite);

interface Face {
  e1: Vec;
  e2: Vec;
  tv: Vec;
  q: Vec;
  tn: number;
  cap: Vec;
  threshold: number;
  unbounded: boolean;
}

export class CorneaRayIndex {
  private readonly faces: Face[] = [];
  lastCandidatePairs = 0;
  lastFallbackRays = 0;

  // Triangles are flattened triples of source XYZ vertices.
  constructor(center: ArrayLike<number>, triangles: ArrayLike<number>) {
    if (center.length !== 3 || triangles.length === 0 || triangles.length % 9 !== 0) {
      throw new Error('Radial index requires a finite center and nonempty triangles');
    }
    const c = read(center, 0);
    if (!finite(c)) throw new Error('Invalid center');
    for (let offset = 0; offset < triangles.length; offset += 9) {
      const a = sub(read(triangles, offset), c);
      const b = sub(read(triangles, offset+3), c);
      const d = sub(read(triangles, offset+6), c);
      if (![a,b,d].every(finite)) throw new Error('Invalid triangles');
      const e1 = sub(b,a), e2 = sub(d,a), tv = scale(a,-1), q = cross(tv,e1);
      const radii = [norm(a),norm(b),norm(d)];
      if (!radii.every(Number.isFinite)) throw new Error('Triangle coordinates are too large for radial indexing');
      const unit = [a,b,d].map((v,i)=>scale(v,1/Math.max(radii[i],1e-30)));
      const capsum: Vec = [unit[0][0]+unit[1][0]+unit[2][0],unit[0][1]+unit[1][1]+unit[2][1],unit[0][2]+unit[1][2]+unit[2][2]];
      const caplen = norm(capsum), cap = scale(capsum,1/Math.max(caplen,1e-30));
      const threshold = Math.min(...unit.map(v=>dot(v,cap)));
      const minradius = Math.min(...radii), maxradius = Math.max(...radii);
      const pad = 8*BARY_EPS*maxradius/Math.max(minradius*threshold,1e-30)+1e-11;
      this.faces.push({
        e1,e2,tv,q,tn:dot(e2,q),cap,threshold:threshold-pad,
        unbounded:caplen<1e-8 || minradius<1e-12 || threshold<=pad,
      });
    }
  }

  private cast(dir: Vec, dense: boolean): number {
    let nearest = Infinity;
    for (const face of this.faces) {
      if (!dense && !face.unbounded && dot(dir,face.cap)<face.threshold) continue;
      this.lastCandidatePairs++;
      const h = cross(dir,face.e2), det = dot(face.e1,h);
      if (Math.abs(det)<=DET_EPS) continue;
      const inv = 1/det, u = dot(face.tv,h)*inv, v = dot(dir,face.q)*inv;
      const t = face.tn*inv;
      if (u>=-BARY_EPS && v>=-BARY_EPS && u+v<=1+BARY_EPS && t>0) {
        nearest = Math.min(nearest,t);
      }
    }
    return nearest;
  }

  // Input flattened XYZ directions; normalized internally. Infinity means no hit.
  radii(directions: ArrayLike<number>, dense = false): Float64Array {
    if (directions.length%3!==0) throw new Error('Rays must be finite XYZ directions');
    const out = new Float64Array(directions.length/3);
    this.lastCandidatePairs = 0;
    this.lastFallbackRays = 0;
    for (let i=0;i<out.length;i++) {
      const dir = read(directions,i*3), r = norm(dir);
      if (!finite(dir) || !Number.isFinite(r) || r<=1e-30) throw new Error('Ray direction must be finite and nonzero');
      const unit = scale(dir,1/r);
      let hit = this.cast(unit,dense);
      if (!dense && !Number.isFinite(hit)) {
        this.lastFallbackRays++;
        hit = this.cast(unit,true);
      }
      out[i] = hit;
    }
    return out;
  }
}
