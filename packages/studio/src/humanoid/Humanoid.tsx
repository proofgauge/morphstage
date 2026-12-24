import { useEffect, useMemo, useRef, useState } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { actorEyeAsset, applyMorphs, loadGnmAsset, type GnmAsset } from '../gnm/load';
import { eyeMaterialGroups } from '../gnm/eyeMaterials';
import { skinSurface } from '../gnm/skinReflectance';
import { forwardKinematics, linearBlendSkin, recomputeNormals, skinNormals } from '../gnm/lbs';
import { applyAnatomy, applyRom, correctiveWeights, evaluateAnimation, poseToLocal, type GaitState, type JointOverrides, type PostureState } from '../motion/engine';
import { applyLife, type LifeState } from '../motion/life';
import { orientPoints, plantOffset, shiftY, shouldPlant } from '../motion/orient';
import { plantLocomotion, shiftXYZ } from '../motion/plant';
import { applyWindCards, applyWindGarment, darkenHex, rainLines, resolveWeather, resolveWind, windForce, type WeatherState, type WindState } from '../weather/fx';
import { buildHairCards, buildWardrobe, plantStaff, resolveWardrobe, skinLayer, type WardrobeState } from '../wardrobe/build';
import { buildHairGroom, applyGroomWind, groomSurface } from '../wardrobe/hairGroom';
import type { HairDetail } from '../contract/hairControls';
import { FACIAL_REGIONS, facialRegionActive, facialPreviewKey, resolveFacialControls, type FacialControls, type FacialRegion } from '../contract/facialControls';
import { bindFacialPreview, buildFacialPreview, requestedFacialCount } from '../wardrobe/facialPreview';
import { isTextile, textileMaterialParameters } from '../wardrobe/fabricReflectance';
import { coupleShellWind, resolveGarmentCollisions } from '../wardrobe/collide';
import { FABRIC_SPECS, canonicalLook, type LookId, type MorphState } from './morphs';

export type HairPreviewCount = {kind:'legacy_cards'|'groom_clumps'|'off';count:number};
export type FacialPreviewReport={key:string; state:'legacy'|'off'|'hidden'|'unsupported'|'ready'; counts:Record<FacialRegion,number>; requested:Record<FacialRegion,number>; reason?:string};

export interface HumanoidProps {
  morphs: MorphState;
  outfit: string;
  outfitColor: string;
  skinHex: string;
  clip: string;
  playing: boolean;
  time: number;
  look: LookId | string;
  hair: string;
  hairColor: string;
  hairDensity?: number;
  hairPresent?: boolean;
  hairDetail?: HairDetail;
  hairLengthM?: number;
  onHairPreviewCount?: (count:HairPreviewCount)=>void;
  facialControls?: FacialControls;
  onFacialPreviewReport?: (report:FacialPreviewReport)=>void;
  beard: string;
  beardColor: string;
  eyeColor: string;
  wardrobe?: Partial<WardrobeState>;
  wind?: Partial<WindState>;
  weather?: Partial<WeatherState>;
  sequence?: { clip: string; duration: number; blend?: number }[];
  posture?: Partial<PostureState>;
  gait?: Partial<GaitState>;
  life?: Partial<LifeState>;
  jawOpen?: number;
  pose?: JointOverrides;
  presentation?: 'normal' | 'shadow_only' | 'silhouette';
}

function applyPresentation(root: THREE.Object3D, presentation: HumanoidProps['presentation']) {
  const shadowOnly = presentation === 'shadow_only';
  root.traverse((child) => {
    const mesh = child as THREE.Mesh;
    if (!mesh.isMesh && !(child as THREE.LineSegments).isLineSegments) return;
    mesh.castShadow = true;
    mesh.receiveShadow = !shadowOnly;
    const material = mesh.material;
    const mats = Array.isArray(material) ? material : material ? [material] : [];
    for (const mat of mats) {
      mat.colorWrite = !shadowOnly;
      mat.depthWrite = !shadowOnly;
      mat.needsUpdate = true;
    }
    if ((child as THREE.LineSegments).isLineSegments) child.visible = !shadowOnly && child.visible;
    if (presentation === 'silhouette' && mesh.isMesh) {
      for (const mat of mats) {
        const colored = mat as THREE.MeshStandardMaterial;
        if (colored.color) colored.color.multiplyScalar(0.22);
      }
    }
  });
}

function geometryFrom(positions: Float32Array, indices: Uint32Array, normals?: Float32Array, colors?: Float32Array): THREE.BufferGeometry {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions.slice(), 3));
  geometry.setIndex(new THREE.BufferAttribute(indices.slice(), 1));
  if (normals) geometry.setAttribute('normal', new THREE.BufferAttribute(normals.slice(), 3));
  else geometry.computeVertexNormals();
  if (colors) geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  return geometry;
}

function anatomyColors(asset: GnmAsset): Float32Array {
  const n = asset.manifest.vertexCount;
  const colors = new Float32Array(n * 3);
  for (let i = 0; i < n; i += 1) {
    const bone = asset.anatomy.bone[i];
    let muscle = asset.anatomy.muscle[i];
    for (const key of ['pectoralis', 'deltoid', 'rectus', 'oblique', 'biceps', 'triceps', 'quadriceps', 'gastrocnemius', 'trapezius', 'scm']) {
      muscle = Math.max(muscle, asset.anatomy[key]?.[i] ?? 0);
    }
    const fat = asset.anatomy.fat[i];
    const rest = Math.max(0, 1 - Math.min(1, bone + muscle + fat));
    colors[i * 3] = 0.72 * muscle + 0.86 * bone + 0.78 * fat + 0.55 * rest;
    colors[i * 3 + 1] = 0.22 * muscle + 0.8 * bone + 0.62 * fat + 0.38 * rest;
    colors[i * 3 + 2] = 0.18 * muscle + 0.7 * bone + 0.38 * fat + 0.3 * rest;
  }
  return colors;
}

export function Humanoid(props: HumanoidProps) {
  const group = useRef<THREE.Group>(null);
  const [asset, setAsset] = useState<GnmAsset | null>(null);
  const countRef=useRef<string>('');
  const reportHair=(value:HairPreviewCount)=>{
    const label=value.kind+':'+value.count;
    if(countRef.current!==label){countRef.current=label;props.onHairPreviewCount?.(value);}
  };
  const faceReportRef=useRef('');
  const reportFace=(value:FacialPreviewReport)=>{
    const label=JSON.stringify(value);
    if(faceReportRef.current!==label){faceReportRef.current=label;props.onFacialPreviewReport?.(value);}
  };
  const faceControls=props.facialControls??resolveFacialControls({});
  const faceBinding=useMemo(()=>{
    if(!asset||faceControls.detail!=='native_strands')return {binding:null,reason:undefined};
    try{return {binding:bindFacialPreview(asset),reason:undefined};}
    catch(e){return {binding:null,reason:e instanceof Error?e.message:'Facial preview unsupported'};}
  },[asset,faceControls.detail]);
  const look = canonicalLook(props.look);
  const anatomy = useMemo(() => (asset ? anatomyColors(asset) : null), [asset]);

  useEffect(() => {
    let live = true;
    loadGnmAsset().then((loaded) => {
      if (live) setAsset(loaded);
    });
    return () => {
      live = false;
    };
  }, []);

  const parts = useMemo(() => {
    if (!asset) return null;
    const skinGeo = geometryFrom(asset.positions, asset.parts.skin, asset.normals, look === 'ecorche' ? anatomy ?? undefined : undefined);
    const eyeOptical = look === 'photoreal';
    const groups = eyeOptical ? eyeMaterialGroups(asset.parts.eye, asset.masks.iris, asset.masks.pupil) : null;
    const eyeGeo = geometryFrom(asset.positions, groups?.indices ?? asset.parts.eye, asset.normals);
    if (groups) {
      let offset = 0;
      groups.counts.forEach((count, index) => {
        if (count) eyeGeo.addGroup(offset, count, index);
        offset += count;
      });
    }
    const irisMat = new THREE.MeshStandardMaterial({ color: props.eyeColor, roughness: eyeOptical ? 0.22 : 0.2 });
    const eyeMat = groups ? [
      new THREE.MeshStandardMaterial({ color: '#f4f1ea', roughness: 0.18 }), irisMat,
      new THREE.MeshStandardMaterial({ color: '#050505', roughness: 0.28 }),
    ] : irisMat;
    return {
      skin: new THREE.Mesh(skinGeo, new THREE.MeshPhysicalMaterial({ color: props.skinHex, ...(look === 'photoreal' ? skinSurface(0) : { roughness: 0.42, clearcoat: 0.08 }) })),
      eye: new THREE.Mesh(eyeGeo, eyeMat),
      cornea: new THREE.Mesh(geometryFrom(asset.positions, asset.parts.cornea, asset.normals), new THREE.MeshPhysicalMaterial(eyeOptical
        ? { color: '#ffffff', roughness: 0.04, transmission: 1, ior: 1.376, thickness: 0.003, opacity: 1 }
        : { color: '#dfe7ef', roughness: 0.04, transmission: 0.7, transparent: true, opacity: 0.35 })),
      teeth: new THREE.Mesh(geometryFrom(asset.positions, asset.parts.teeth, asset.normals), new THREE.MeshStandardMaterial({ color: '#f3efe4', roughness: 0.28 })),
      tongue: new THREE.Mesh(geometryFrom(asset.positions, asset.parts.tongue, asset.normals), new THREE.MeshStandardMaterial({ color: '#b85b62', roughness: 0.4 })),
      hair: new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshStandardMaterial({ color: props.hairColor, roughness: 0.48, side: THREE.DoubleSide })),
      facialBrows:new THREE.Mesh(new THREE.BufferGeometry(),new THREE.MeshStandardMaterial({side:THREE.DoubleSide,roughness:.58})),
      facialJaw:new THREE.Mesh(new THREE.BufferGeometry(),new THREE.MeshStandardMaterial({side:THREE.DoubleSide,roughness:.58})),
      facialMustache:new THREE.Mesh(new THREE.BufferGeometry(),new THREE.MeshStandardMaterial({side:THREE.DoubleSide,roughness:.58})),
      rain: new THREE.LineSegments(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: '#d5e4f2', transparent: true, opacity: 0.55 })),
      garments: new THREE.Group(),
    };
  }, [asset, anatomy, look, props.skinHex, props.eyeColor]);

  useEffect(() => {
    const root = group.current;
    if (!root || !parts) return;
    root.clear();
    Object.values(parts).forEach((obj) => root.add(obj));
    parts.skin.castShadow = true;
    parts.skin.receiveShadow = true;
    parts.hair.castShadow = true;
    for(const mesh of [parts.facialBrows,parts.facialJaw,parts.facialMustache]){mesh.castShadow=true;mesh.visible=false;}
    return () => {
      for(const mesh of [parts.facialBrows,parts.facialJaw,parts.facialMustache]){mesh.geometry.dispose();mesh.material.dispose();}
      root.clear();
    };
  }, [parts]);

  const actor = useMemo(() => asset ? actorEyeAsset(asset, props.morphs) : null, [asset, props.morphs]);
  const sourceAsset = asset;
  useFrame(() => {
    const asset = actor;
    if (!asset || !sourceAsset || !parts) return;
    const t = props.playing || props.clip !== 'none' ? props.time : 0;
    let pose = evaluateAnimation(props.clip, t, props.sequence, props.posture, props.gait, props.pose);
    pose = applyLife(pose, t, props.life, props.jawOpen);
    pose = applyAnatomy(pose);
    pose = applyRom(pose, asset.rig.rom);
    const extras = correctiveWeights(pose);
    const rest = applyMorphs(asset, props.morphs, extras);
    const local = poseToLocal(pose, asset.manifest.jointNames);
    const fk = forwardKinematics(asset.jointBind, asset.jointParent, local, pose.root);
    const hips = Math.max(0, asset.manifest.jointNames.indexOf('hips'));
    const pivot: [number, number, number] = [fk.joints[hips * 3], fk.joints[hips * 3 + 1], fk.joints[hips * 3 + 2]];
    const orient = (points: Float32Array) => orientPoints(points, pivot, pose.orient);
    let body = orient(linearBlendSkin(rest, asset.jointBind, asset.skinIndex, asset.skinWeight, fk.joints, fk.rotations));
    let minY = Infinity;
    for (let i = 1; i < body.length; i += 3) minY = Math.min(minY, body[i]);
    const dy = shouldPlant(pose.support, minY) ? plantOffset(body) : 0;
    body = shiftY(body, dy);
    const plant = plantLocomotion(body, pose.support, t, 'hero', asset.positions);
    body = shiftXYZ(body, plant);
    const normals = recomputeNormals(body, asset.indices);
    const weather = resolveWeather(props.weather, t);
    const wind = resolveWind(props.wind);
    const force = windForce(wind, t, [0, 0, 0]);
    const damp = 1 - weather.wetness * 0.4;
    const wetForce: [number, number, number] = [force[0] * damp, force[1] * damp, force[2] * damp];

    const write = (mesh: THREE.Mesh, positions: Float32Array, nrm?: Float32Array) => {
      const attr = mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
      (attr.array as Float32Array).set(positions);
      attr.needsUpdate = true;
      if (nrm) {
        const n = mesh.geometry.getAttribute('normal') as THREE.BufferAttribute;
        (n.array as Float32Array).set(nrm);
        n.needsUpdate = true;
      } else {
        mesh.geometry.computeVertexNormals();
      }
    };
    write(parts.skin, body, normals);
    write(parts.eye, body, normals);
    write(parts.cornea, body, normals);
    write(parts.teeth, body, normals);
    write(parts.tongue, body, normals);

    const caneHand = props.gait?.cane_hand ?? (props.gait?.limp_side === 'right' ? 'left' : 'right');
    const wardrobe = resolveWardrobe(props.outfit, props.outfitColor, props.wardrobe, caneHand);
    if (
      props.clip === 'walk_cane' &&
      props.outfit !== 'none' &&
      props.outfit !== 'anatomical_figure' &&
      !wardrobe.accessories.includes('staff') &&
      !wardrobe.accessories.includes('cane')
    ) {
      wardrobe.accessories = [...wardrobe.accessories, 'cane'];
    }
    const hideClothes = look === 'ecorche' || look === 'sculpture_marble' || look === 'sculpture_bronze';
    parts.garments.clear();
    if (!hideClothes) {
      const windLayers = [];
      for (const layer of buildWardrobe(asset, rest, wardrobe)) {
        const skinned = skinLayer(layer, asset, fk.joints, fk.rotations);
        let posed = skinned;
        if (layer.name === 'staff' || layer.name === 'cane' || layer.name === 'cane_crook') {
          const handName = caneHand === 'left' ? 'left_hand' : 'right_hand';
          const hi = asset.manifest.jointNames.indexOf(handName);
          posed = plantStaff(layer.positions, posed, [fk.joints[hi * 3], fk.joints[hi * 3 + 1], fk.joints[hi * 3 + 2]]);
        } else {
          const rigid =
            layer.name.startsWith('sandal') ||
            layer.name.startsWith('boot') ||
            layer.name.startsWith('armband') ||
            layer.name.startsWith('bracelet') ||
            layer.name === 'belt' ||
            layer.name === 'circlet' ||
            layer.name === 'headband' ||
            layer.name === 'usekh' ||
            layer.name === 'necklace' ||
            layer.name.startsWith('glasses');
          posed = applyWindGarment(posed, wetForce, t, wind.turbulence, rigid ? 0.05 : 1);
        }
        windLayers.push({ layer, skinned, posed });
      }
      const posedLayers = [];
      for (const { layer, posed } of coupleShellWind(windLayers)) {
        posedLayers.push({ layer, posed: shiftXYZ(shiftY(orient(posed), dy), plant) });
      }
      const collisionNormals = orientPoints(skinNormals(asset.normals, asset.skinIndex, asset.skinWeight, fk.rotations), [0, 0, 0], pose.orient);
      const collisionJoints = shiftXYZ(shiftY(orientPoints(fk.joints, pivot, pose.orient), dy), plant);
      for (const { layer, posed } of resolveGarmentCollisions(body, collisionNormals, asset.masks.skin, posedLayers, collisionJoints, asset.manifest.jointNames)) {
        const color =
          layer.colorKey === 'secondary'
            ? wardrobe.secondary
            : layer.colorKey === 'trim'
              ? wardrobe.trim
              : layer.colorKey === 'accessory'
                ? wardrobe.accessory_color
                : layer.colorKey === 'leather'
                  ? wardrobe.leather_color
                  : wardrobe.primary;
        const fabric = FABRIC_SPECS[wardrobe.fabric] ?? FABRIC_SPECS.cotton;
        const mesh = new THREE.Mesh(
          geometryFrom(posed, layer.indices),
          new THREE.MeshPhysicalMaterial({
            ...(look === 'photoreal' && layer.material === 'fabric' && isTextile(wardrobe.fabric)
              ? textileMaterialParameters(wardrobe.fabric, fabric, weather.wetness, color,
                  layer.colorKey === 'primary' || layer.colorKey === 'secondary')
              : {
                  color: darkenHex(color, weather.wetness, layer.material === 'fabric' ? 0.34 : 0.1),
                  roughness: layer.material === 'metal' ? 0.34 : fabric.roughness - weather.wetness * 0.25,
                  metalness: layer.material === 'metal' ? 0.42 : fabric.metalness,
                  sheen: layer.material === 'fabric' ? fabric.sheen : 0,
                  clearcoat: weather.wetness * 0.35,
                }),
            side: THREE.DoubleSide,
          }),
        );
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        parts.garments.add(mesh);
      }
    }
    if (!parts.garments.parent) group.current?.add(parts.garments);

    const nativePreview=props.hairDetail==='native_strands';
    const visibleHair=(props.hairPresent??true)&&!hideClothes;
    if (visibleHair) {
      const groom=nativePreview?buildHairGroom(sourceAsset,rest,props.hair,props.hairDensity??1,props.hairLengthM):null;
      const hair=groom??buildHairCards(rest,asset.normals,asset.masks.head,props.hair,props.hairDensity??1);
      reportHair({kind:groom?'groom_clumps':'legacy_cards',count:groom?groom.guideCount:hair.sources.length/4});
      if (hair.positions.length) {
        const skinIndex = new Uint16Array(hair.sources.length * 4);
        const skinWeight = new Float32Array(hair.sources.length * 4);
        hair.sources.forEach((src, i) => {
          for (let k = 0; k < 4; k += 1) {
            skinIndex[i * 4 + k] = asset.skinIndex[src * 4 + k];
            skinWeight[i * 4 + k] = asset.skinWeight[src * 4 + k];
          }
        });
        let posed=linearBlendSkin(hair.positions,asset.jointBind,skinIndex,skinWeight,fk.joints,fk.rotations);
        posed=groom?applyGroomWind(posed,wetForce,t,wind.turbulence,groom.tip):applyWindCards(posed,wetForce,t,wind.turbulence);
        posed=shiftXYZ(shiftY(orient(posed),dy),plant);
        parts.hair.geometry.dispose();
        parts.hair.geometry=geometryFrom(posed,hair.indices);
        if(groom){
          if(!(parts.hair.material instanceof THREE.MeshPhysicalMaterial)){
            parts.hair.material.dispose();
            parts.hair.material=new THREE.MeshPhysicalMaterial({side:THREE.DoubleSide,metalness:0});
          }
          const mat=parts.hair.material as THREE.MeshPhysicalMaterial;
          const surface=groomSurface(weather.wetness);
          mat.color.set(darkenHex(props.hairColor,weather.wetness,.22));
          mat.roughness=surface.roughness;
          mat.specularIntensity=surface.specular;
          mat.clearcoat=surface.coat;
          mat.clearcoatRoughness=surface.coatRoughness;
        }else{
          if(parts.hair.material instanceof THREE.MeshPhysicalMaterial){
            parts.hair.material.dispose();
            parts.hair.material=new THREE.MeshStandardMaterial({side:THREE.DoubleSide});
          }
          parts.hair.material.color.set(darkenHex(props.hairColor,weather.wetness,.22));
          parts.hair.material.roughness=.48-weather.wetness*.28;
        }
        parts.hair.visible=true;
      }else{parts.hair.visible=false;}
    } else {
      reportHair({kind:'off',count:0});
      if(parts.hair.visible){
        parts.hair.geometry.dispose();
        parts.hair.geometry=new THREE.BufferGeometry();
      }
      parts.hair.visible=false;
    }

    // Independent semantic guide ribbons on the *final* posed body. The
    // preview is deliberately not a native-strand/contact simulation.
    const faceMeshes={brows:parts.facialBrows,jaw:parts.facialJaw,mustache:parts.facialMustache};
    const counts={brows:0,jaw:0,mustache:0},requested={brows:0,jaw:0,mustache:0};
    const report:FacialPreviewReport={key:facialPreviewKey(faceControls),state:'legacy',counts,requested};
    const clearFace=(region:FacialRegion)=>{
      const mesh=faceMeshes[region];
      if(mesh.visible){mesh.geometry.dispose();mesh.geometry=new THREE.BufferGeometry();}
      mesh.visible=false;
    };
    if(faceControls.detail==='native_strands'){
      if(hideClothes)report.state='hidden';
      else if(!FACIAL_REGIONS.some(r=>facialRegionActive(faceControls,r)))report.state='off';
      else if(!faceBinding.binding){report.state='unsupported';report.reason=faceBinding.reason??'Optional facial semantic pack missing';}
      else {
        try{
          for(const region of FACIAL_REGIONS){
            if(!facialRegionActive(faceControls,region)){clearFace(region);continue;}
            const control=faceControls.regions[region],binding=faceBinding.binding[region];
            const preview=buildFacialPreview(binding,body,normals,control);
            const mesh=faceMeshes[region];
            mesh.geometry.dispose();
            mesh.geometry=geometryFrom(preview.positions,preview.indices);
            mesh.material.color.set(control.color);
            mesh.visible=preview.count>0;
            counts[region]=preview.count;
            requested[region]=requestedFacialCount(binding,control);
          }
          report.state='ready';
        }catch(e){
          report.state='unsupported';report.reason=e instanceof Error?e.message:'Facial guide build failed';
          for(const r of FACIAL_REGIONS){counts[r]=0;requested[r]=0;}
        }
      }
    }
    if(report.state!=='ready')for(const region of FACIAL_REGIONS)clearFace(region);
    reportFace(report);

    const skinMat = parts.skin.material as THREE.MeshPhysicalMaterial;
    if (look === 'ecorche') {
      skinMat.vertexColors = true;
      skinMat.color.set('#ffffff');
      skinMat.clearcoat = 0.05;
    } else if (look === 'sculpture_marble') {
      skinMat.vertexColors = false;
      skinMat.color.set('#e6e1d6');
      skinMat.roughness = 0.38;
      skinMat.metalness = 0.02;
    } else if (look === 'sculpture_bronze') {
      skinMat.vertexColors = false;
      skinMat.color.set('#6e7a62');
      skinMat.roughness = 0.42;
      skinMat.metalness = 0.78;
    } else {
      skinMat.vertexColors = false;
      skinMat.color.set(darkenHex(props.skinHex, weather.wetness, 0.12));
      if (look === 'photoreal') {
        Object.assign(skinMat, skinSurface(weather.wetness));
      } else {
        skinMat.roughness = 0.42 - weather.wetness * 0.26;
        skinMat.clearcoat = 0.08 + weather.wetness * 0.7;
      }
      skinMat.metalness = 0;
    }
    skinMat.needsUpdate = true;

    const rain = rainLines(weather.rain_intensity, wetForce, t);
    parts.rain.geometry.dispose();
    const rainGeo = new THREE.BufferGeometry();
    rainGeo.setAttribute('position', new THREE.BufferAttribute(rain, 3));
    parts.rain.geometry = rainGeo;
    parts.rain.visible = weather.rain_intensity > 0.01;

    if (group.current) {
      group.current.rotation.y = props.clip === 'turntable' ? t * 0.7 : 0;
      applyPresentation(group.current, props.presentation);
    }
  });

  return <group ref={group} />;
}

export function collectExportRoot(): THREE.Group {
  return new THREE.Group();
}
