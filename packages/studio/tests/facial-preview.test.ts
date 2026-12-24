import {describe,it,expect} from 'vitest';
import groupSpec from '../../../schema/facial-groom-groups.json';
import {bindFacialPreview,buildFacialPreview,facialPreviewMasks,hasFacialPreviewPack,requestedFacialCount} from '../src/wardrobe/facialPreview';
import {FACIAL_REGIONS,FACIAL_PROFILES,resolveFacialControls} from '../src/contract/facialControls';
import type {GnmAsset} from '../src/gnm/load';

// Synthetic anatomical-regions fixture, not a real GNM asset or appearance proof.
function fixture():GnmAsset{
  const p=[
    [-.046,1.532,.15],[-.025,1.532,.15],[-.030,1.545,.15],
    [.025,1.532,.15],[.046,1.532,.15],[.030,1.545,.15],
    [.03,1.33,.15],[.05,1.34,.15],[.037,1.35,.15],
    [.01,1.38,.15],[.025,1.38,.15],[.02,1.40,.15],
    [0,1.53,.15],[0,1.7,0],
  ];
  const count=p.length,tri=[0,1,2,3,4,5,6,7,8,9,10,11,0,1,12];
  const groups=Object.fromEntries(groupSpec.groups.map(name=>[name,new Uint8Array(count)]));
  for(const name of groupSpec.groups)groups[name][12]=1;
  for(const [name,ids] of [['left_brow_region',[0,1,2]],['right_brow_region',[3,4,5]],['chin_region',[6,7,8]],['upper_lip_region',[9,10,11]]] as const)for(const i of ids)groups[name][i]=1;
  const weights=new Float32Array(count*4);for(let i=0;i<count;i++)weights[4*i]=1;
  return {
    manifest:{schema:'synthetic-fixture',vertexCount:count,triangleCount:tri.length/3,jointCount:3,jointNames:['head','left_eye','right_eye'],morphs:[],correctives:[],anatomy:[],chunks:{},parts:{},sourceWeightsSha256:groupSpec.sourceWeightsSha256,facialGroomGroups:[...groupSpec.groups]},
    positions:Float32Array.from(p.flat()),normals:Float32Array.from(p.flatMap(()=>[0,0,1])),
    skinIndex:new Uint16Array(count*4),skinWeight:weights,jointBind:new Float32Array([0,1.6,0,-.033,1.5,.08,.033,1.5,.08]),jointParent:new Int16Array(3).fill(-1),
    indices:Uint32Array.from(tri),uvs:new Float32Array(count*2),morphs:{},correctives:{},anatomy:{},masks:{skin:new Uint8Array(count).fill(1),head:new Uint8Array(count).fill(1)},parts:{},facialGroomGroups:groups,
    rig:{rom:{},scapulohumeral:{onset_deg:30,ratio:.33}},
  };
}
describe('semantic facial preview guides',()=>{
  it('never invents facial roots for missing or incompatible semantic packs',()=>{
    const a=fixture();expect(hasFacialPreviewPack(a)).toBe(true);
    expect(hasFacialPreviewPack({...a,facialGroomGroups:undefined})).toBe(false);
    expect(()=>bindFacialPreview({...a,facialGroomGroups:undefined})).toThrow();
    expect(()=>bindFacialPreview({...a,manifest:{...a.manifest,sourceWeightsSha256:'other'}})).toThrow();
    const groups={...a.facialGroomGroups!,eyes:new Uint8Array(a.manifest.vertexCount)};
    expect(()=>bindFacialPreview({...a,facialGroomGroups:groups})).toThrow();
  });
  it('admits only source semantic facial skin triangles and retains center roots through pose changes',()=>{
    const a=fixture(),m=facialPreviewMasks(a),b=bindFacialPreview(a);
    expect([...m.brows].flatMap((v,i)=>v?[i]:[])).toEqual([0,1,2,3,4,5]);
    expect([...m.jaw].flatMap((v,i)=>v?[i]:[])).toEqual([6,7,8]);
    expect([...m.mustache].flatMap((v,i)=>v?[i]:[])).toEqual([9,10,11]);
    const moved=a.positions.slice();
    for(let i=0;i<moved.length;i+=3){moved[i]+=.2;moved[i+1]+=.3;moved[i+2]+=.4;}
    for(const region of FACIAL_REGIONS){
      expect(b[region].roots.every(r=>r.tri.every(i=>m[region][i]===1))).toBe(true);
      expect(b[region].roots.length).toBeLessThanOrEqual(FACIAL_PROFILES[region].previewMax);
      const c={...resolveFacialControls({}).regions[region],present:true};
      const full=buildFacialPreview(b[region],a.positions,a.normals,c);
      const posed=buildFacialPreview(b[region],moved,a.normals,c);
      expect(full.count).toBeGreaterThan(0);
      expect(full.count).toBeLessThanOrEqual(requestedFacialCount(b[region],c));
      expect(posed.count).toEqual(full.count);
      expect(full.indices.every(i=>i<full.positions.length/3)).toBe(true);
      for(let i=0;i<full.roots.length;i++)expect(posed.roots[i]-full.roots[i]).toBeCloseTo([.2,.3,.4][i%3],5);
      for(let i=0;i<full.count;i++)for(let j=0;j<3;j++)expect(.5*(full.positions[i*18+j]+full.positions[i*18+3+j])).toBeCloseTo(full.roots[i*3+j],5);
      const half=buildFacialPreview(b[region],a.positions,a.normals,{...c,density:.5});
      expect(half.count).toBeLessThanOrEqual(full.count);
      expect([...half.roots]).toEqual([...full.roots.slice(0,half.count*3)]);
      const longer=buildFacialPreview(b[region],a.positions,a.normals,{...c,length_m:FACIAL_PROFILES[region].maximum});
      expect(longer.roots).toEqual(full.roots);
      expect(longer.positions).not.toEqual(full.positions);
      expect(buildFacialPreview(b[region],a.positions,a.normals,{...c,present:false}).positions.length).toBe(0);
      expect(buildFacialPreview(b[region],a.positions,a.normals,{...c,density:0}).count).toBe(0);
      expect(requestedFacialCount(b[region],{...c,density:0})).toBe(0);
    }
  });
});
