import { ContactShadows, Grid, OrbitControls } from '@react-three/drei';
import { useFrame, useThree } from '@react-three/fiber';
import { DepthOfField, EffectComposer } from '@react-three/postprocessing';
import { useEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';
import { Humanoid, type HumanoidProps } from '../humanoid/Humanoid';
import type { LookId, MorphState } from '../humanoid/morphs';
import type { JointOverrides } from '../motion/engine';
import { locomotionTravel } from '../motion/engine';
import { lookHeight } from '../motion/orient';
import { lookBackground, lookNeedsOverlay, stylizeImage } from '../looks/stylize';
import { canonicalLook } from '../humanoid/morphs';
import { focalToFov, sampleCamera, type CameraKey, type SceneDocument } from '../contract/scene';
import { facialControlFields, inheritFacialFields, resolveFacialControls } from '../contract/facialControls';
import { kelvinHex, PRESET_LIGHTING, sunPosition, type LightingState } from '../lighting/rig';
import type { WardrobeState } from '../wardrobe/build';
import type { WeatherState, WindState } from '../weather/fx';

interface StudioSceneProps extends Omit<HumanoidProps, 'morphs'> {
  morphs: MorphState;
  focalMm: number;
  dof: boolean;
  fstop: number;
  lighting: LightingState;
  cameraKeys: CameraKey[];
  orbitEnabled: boolean;
  look: LookId | string;
  wardrobe?: Partial<WardrobeState>;
  wind?: Partial<WindState>;
  weather?: Partial<WeatherState>;
  cast?: SceneDocument['character'][];
  skinFor?: (member: SceneDocument['character']) => string;
  presentation?: 'normal' | 'shadow_only' | 'silhouette';
  pose?: JointOverrides;
  backgroundUrl?: string | null;
  plateLight?: { sky: string; ground: string } | null;
  plateExposure?: number;
  lightWrap?: number;
}

function PlateBackground({ url }: { url: string }) {
  const texture = useMemo(() => {
    const loaded = new THREE.TextureLoader().load(url);
    loaded.colorSpace = THREE.SRGBColorSpace;
    return loaded;
  }, [url]);
  return <primitive attach="background" object={texture} />;
}

function SoftKey({ position, intensity, color }: { position: [number, number, number]; intensity: number; color: string }) {
  return (
    <directionalLight
      position={position}
      intensity={intensity}
      color={color}
      castShadow
      shadow-mapSize={[2048, 2048]}
      shadow-radius={10}
      shadow-bias={-0.00035}
      shadow-camera-near={0.4}
      shadow-camera-far={36}
      shadow-camera-left={-12}
      shadow-camera-right={12}
      shadow-camera-top={12}
      shadow-camera-bottom={-12}
    />
  );
}

function ToneGrade({ exposure }: { exposure: number }) {
  const { gl } = useThree();
  useEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = Math.pow(2, exposure);
    gl.outputColorSpace = THREE.SRGBColorSpace;
  }, [gl, exposure]);
  return null;
}

function Lights({ lighting, look, presentation }: { lighting: LightingState; look: string; presentation: 'normal' | 'shadow_only' | 'silhouette' }) {
  const id = canonicalLook(look);
  const sun = lighting.sun;
  const keyPos = sunPosition(sun);
  const keyColor = kelvinHex(sun.temperature_k);
  const fill = Math.max(0.06, sun.intensity / Math.max(1, lighting.contrast_ratio));
  const lift = lighting.shadow_lift;
  if (presentation === 'shadow_only') {
    return (
      <>
        <hemisphereLight args={['#efe4d2', '#6a5c4c', 0.28 + lift * 0.12]} />
        <SoftKey position={keyPos} intensity={3.4 * sun.intensity} color={keyColor} />
      </>
    );
  }
  if (presentation === 'silhouette') {
    return (
      <>
        <ambientLight intensity={0.02} color="#1a1612" />
        <SoftKey position={keyPos} intensity={4.8 * sun.intensity} color={keyColor} />
      </>
    );
  }
  if (id === 'baroque') {
    return (
      <>
        <ambientLight intensity={0.62 + lift * 0.2} color="#8a684c" />
        <hemisphereLight args={['#c4a07a', '#2a1c14', 0.42 + lift * 0.16]} />
        <spotLight position={keyPos} intensity={28 * sun.intensity} angle={0.52} penumbra={0.42} color="#ffd2a1" castShadow />
        <spotLight position={[-2.2, 1.2, 1.4]} intensity={fill * 6.4 + lift * 3.4 + 1.6} angle={0.85} penumbra={0.9} color="#a87858" />
      </>
    );
  }
  if (id === 'stained_glass') {
    return (
      <>
        <ambientLight intensity={0.12 + lift * 0.1} />
        <directionalLight position={[0.2, 1.4, -3.2]} intensity={3.4} color="#7aa2ff" />
        <directionalLight position={[-1.4, 2.2, -2.4]} intensity={2.2} color="#ff6b6b" />
        <spotLight position={[0, 2.8, 2.4]} intensity={4} angle={0.6} penumbra={0.5} color="#ffe7a8" />
      </>
    );
  }
  if (id === 'byzantine_icon' || id === 'byzantine_mosaic') {
    return (
      <>
        <ambientLight intensity={0.7} color="#f4efe4" />
        <directionalLight position={[0.4, 3.2, 2.8]} intensity={1.05} color="#fff3dc" />
      </>
    );
  }
  if (id === 'fresco') {
    return (
      <>
        <hemisphereLight args={['#efe6d4', '#8a7a62', 0.95]} />
        <directionalLight position={[2.2, 4.5, 2.4]} intensity={1.15} color="#f4ead8" />
      </>
    );
  }
  if (lighting.preset === 'moonlit_night') {
    return (
      <>
        <hemisphereLight args={['#8aa2cc', '#0c1220', 0.22 + lift * 0.45 + fill * 0.42]} />
        <directionalLight position={keyPos} intensity={1.9 * sun.intensity} color={keyColor} castShadow />
        <directionalLight position={[keyPos[0] * 0.4, keyPos[1] + 0.6, -Math.abs(keyPos[2]) - 1.2]} intensity={(0.18 + fill * 1.35) * sun.intensity} color="#9eb6e8" />
        <spotLight position={[-2.2, 2.4, 1.8]} intensity={0.35 + fill * 7.2 + lift * 3.2} angle={0.9} penumbra={0.85} color="#8aa0cc" />
      </>
    );
  }
  if (lighting.preset === 'caravaggio_candle') {
    return (
      <>
        <ambientLight intensity={0.03 + lift * 0.1} color="#3a2418" />
        <spotLight position={keyPos} intensity={26 * sun.intensity} angle={0.32} penumbra={0.22} color={keyColor} castShadow />
        <spotLight position={[-2.2, 1.2, 1.4]} intensity={fill * 1.4} angle={0.7} penumbra={0.9} color="#3a2a22" />
      </>
    );
  }
  if (lighting.preset === 'cathedral_glass') {
    return (
      <>
        <ambientLight intensity={0.06 + lift * 0.12 + fill * 0.08} />
        <directionalLight position={keyPos} intensity={2.8 * sun.intensity} color="#7aa2ff" />
        <directionalLight position={[-1.4, 2.2, -2.4]} intensity={1.8} color="#ff6b6b" />
        <spotLight position={[0.2, 2.6, 2.2]} intensity={1.6 + fill * 2.4 + lift * 2} angle={0.6} penumbra={0.5} color="#ffe7a8" />
      </>
    );
  }
  if (lighting.preset === 'golden_hour') {
    return (
      <>
        <hemisphereLight args={['#f0c090', '#3a2418', 0.22 + lift * 0.3 + fill * 0.28]} />
        <directionalLight position={keyPos} intensity={2.1 * sun.intensity} color={keyColor} castShadow />
        <spotLight position={[0.2, 2.4, -2.6]} intensity={8 * sun.intensity} angle={0.5} penumbra={0.45} color={keyColor} />
        <spotLight position={[-2.4, 1.8, 2.2]} intensity={fill * 3.2} angle={0.7} penumbra={0.8} color="#f0d2b0" />
      </>
    );
  }
  if (lighting.preset === 'rainy_dusk') {
    return (
      <>
        <hemisphereLight args={['#8aa0b8', '#1a1e24', 0.4 + lift * 0.35]} />
        <directionalLight position={keyPos} intensity={1.1 * sun.intensity} color={keyColor} castShadow />
        <spotLight position={[2.2, 1.8, 2.0]} intensity={fill * 4} angle={0.7} penumbra={0.8} color="#9aadc4" />
      </>
    );
  }
  if (lighting.preset === 'dramatic_rim') {
    return (
      <>
        <ambientLight intensity={0.05 + lift * 0.16 + fill * 0.12} />
        <spotLight position={keyPos} intensity={18 * sun.intensity} angle={0.5} penumbra={0.6} color="#9ecbff" castShadow />
        <spotLight position={[2.6, 1.6, 2.4]} intensity={1.2 + fill * 8} angle={0.75} penumbra={0.8} color={keyColor} />
      </>
    );
  }
  if (lighting.preset === 'soft_daylight') {
    return (
      <>
        <hemisphereLight args={['#d7e6f5', '#6b5a48', 0.45 + lighting.hdri_strength * 0.2 + lift * 0.2 + fill * 0.55]} />
        <directionalLight position={keyPos} intensity={1.6 * sun.intensity} color={keyColor} castShadow />
        <directionalLight position={[-2.4, 2.2, 2.4]} intensity={fill * 1.1} color="#e7eef8" />
      </>
    );
  }
  if (lighting.preset === 'studio_highkey' || lighting.preset === 'clean_studio') {
    return (
      <>
        <ambientLight intensity={0.45 + lift * 0.4} />
        <directionalLight position={keyPos} intensity={1.8 * sun.intensity} color={keyColor} castShadow />
        <directionalLight position={[-2.5, 3, 2]} intensity={1.2 * fill + lift} color="#f4f7ff" />
      </>
    );
  }
  return (
    <>
      <ambientLight intensity={0.12 + lighting.hdri_strength * 0.08 + lift * 0.28} />
      <spotLight position={keyPos} intensity={16 * sun.intensity} angle={0.45} penumbra={0.5} color={keyColor} castShadow />
      <spotLight position={[-2.8, 2.2, 1.8]} intensity={6 * fill + lift * 3} angle={0.6} penumbra={0.7} color="#c9dcff" />
      <spotLight position={[0.2, 2.8, -2.8]} intensity={10} angle={0.5} penumbra={0.4} color="#ffffff" />
    </>
  );
}

function shadowFrame(sun: LightingState['sun']): { target: [number, number, number]; distance: number } {
  const az = (sun.azimuth_deg * Math.PI) / 180;
  return {
    target: [-Math.sin(az) * 0.85, 0.42, -Math.cos(az) * 0.35],
    distance: 6.6,
  };
}

function CameraRig({
  keys,
  time,
  focalMm,
  playing,
  orbitEnabled,
  clip,
  presentation,
  sun,
}: {
  keys: CameraKey[];
  time: number;
  focalMm: number;
  playing: boolean;
  orbitEnabled: boolean;
  clip: string;
  presentation: 'normal' | 'shadow_only' | 'silhouette';
  sun: LightingState['sun'];
}) {
  const { camera } = useThree();
  const sampled = useMemo(() => sampleCamera(keys, time), [keys, time]);
  const framed = useRef(presentation);
  useFrame(() => {
    const persp = camera as THREE.PerspectiveCamera;
    persp.fov = focalToFov(focalMm);
    persp.updateProjectionMatrix();
    const shadow = presentation === 'shadow_only' ? shadowFrame(sun) : null;
    if (shadow && framed.current !== presentation) {
      persp.position.set(shadow.target[0] * 0.15, 1.55, shadow.distance);
      persp.lookAt(shadow.target[0], shadow.target[1], shadow.target[2]);
      framed.current = presentation;
    } else if (!shadow) {
      framed.current = presentation;
    }
    if (!playing && orbitEnabled) return;
    const orbit = THREE.MathUtils.degToRad(sampled.orbit_deg);
    const elev = THREE.MathUtils.degToRad(shadow ? 12 : sampled.elevation_deg);
    const dist = shadow ? Math.max(sampled.distance, shadow.distance) : sampled.distance;
    const travel = locomotionTravel(clip, time);
    const targetY = shadow ? shadow.target[1] : lookHeight(clip, time);
    const targetX = shadow ? shadow.target[0] : travel[0];
    const targetZ = shadow ? shadow.target[2] : travel[1];
    persp.position.set(targetX + Math.sin(orbit) * Math.cos(elev) * dist, targetY + Math.sin(elev) * dist, targetZ + Math.cos(orbit) * Math.cos(elev) * dist);
    persp.lookAt(targetX, targetY, targetZ);
  });
  return null;
}

function LookOverlay({ look }: { look: string }) {
  const { gl } = useThree();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  useEffect(() => {
    const canvas = document.createElement('canvas');
    canvas.className = 'look-overlay';
    canvas.style.position = 'absolute';
    canvas.style.inset = '0';
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    canvas.style.pointerEvents = 'none';
    gl.domElement.parentElement?.appendChild(canvas);
    canvasRef.current = canvas;
    return () => {
      canvas.remove();
    };
  }, [gl]);

  useFrame(() => {
    const overlay = canvasRef.current;
    if (!overlay) return;
    const active = lookNeedsOverlay(look);
    overlay.style.display = active ? 'block' : 'none';
    if (!active) return;
    const source = gl.domElement;
    overlay.width = source.width;
    overlay.height = source.height;
    const ctx = overlay.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(source, 0, 0);
    const image = ctx.getImageData(0, 0, overlay.width, overlay.height);
    ctx.putImageData(stylizeImage(image, look), 0, 0);
  });
  return null;
}

export function StudioScene(props: StudioSceneProps) {
  const lookId = canonicalLook(props.look);
  const presentation = props.presentation ?? 'normal';
  const stageBg = PRESET_LIGHTING[props.lighting.preset]?.background ?? '#0c0e12';
  const materialLook = lookId === 'photoreal' || lookId === 'ecorche' || lookId === 'sculpture_marble' || lookId === 'sculpture_bronze';
  const background =
    presentation === 'silhouette' ? '#f3ead8' : presentation === 'shadow_only' ? '#d8cfc0' : materialLook ? stageBg : lookBackground(props.look);
  const cast = props.cast && props.cast.length > 0 ? props.cast : null;
  const travel = locomotionTravel(props.clip, props.time);
  const targetY = lookHeight(props.clip, props.time);
  const floor = presentation === 'shadow_only' ? '#cfc4b2' : presentation === 'silhouette' ? '#e7dcc8' : props.lighting.preset === 'moonlit_night' ? '#0b1018' : props.lighting.preset === 'rainy_dusk' ? '#12161c' : '#151922';
  const plate = props.backgroundUrl;
  return (
    <>
      <ToneGrade exposure={(presentation === 'silhouette' ? props.lighting.exposure + 0.15 : props.lighting.exposure) + (props.plateExposure ?? 0)} />
      {plate ? <PlateBackground url={plate} /> : <color attach="background" args={[background]} />}
      <Lights lighting={props.lighting} look={props.look} presentation={presentation} />
      {props.plateLight ? (
        <>
          <hemisphereLight args={[props.plateLight.sky, props.plateLight.ground, 0.42]} />
          <directionalLight position={[-2.4, 2.2, -2.8]} intensity={0.55 + (props.lightWrap ?? 0.35)} color={props.plateLight.sky} />
        </>
      ) : null}
      <CameraRig keys={props.cameraKeys} time={props.time} focalMm={props.focalMm} playing={props.playing} orbitEnabled={props.orbitEnabled} clip={props.clip} presentation={presentation} sun={props.lighting.sun} />
      {cast
        ? cast.map((member, index) => (
            <group
              key={member.id ?? `cast_${index}`}
              position={[member.placement?.x ?? (index - (cast.length - 1) / 2) * 1.15, 0, member.placement?.z ?? 0]}
              rotation={[0, ((member.placement?.yaw_deg ?? 0) * Math.PI) / 180, 0]}
            >
              <Humanoid
                morphs={index === 0 ? props.morphs : member.morphs}
                outfit={index === 0 ? props.outfit : member.outfit}
                outfitColor={index === 0 ? props.outfitColor : member.outfit_color}
                skinHex={index === 0 ? props.skinHex : props.skinFor ? props.skinFor(member) : props.skinHex}
                clip={props.clip}
                playing={props.playing}
                time={props.time}
                look={props.look}
                hair={member.hair ?? props.hair}
                hairColor={member.hair_color ?? props.hairColor}
                hairDensity={member.hair_density ?? props.hairDensity}
                hairPresent={member.hair_present ?? props.hairPresent}
                hairDetail={member.hair_detail ?? props.hairDetail}
                hairLengthM={member.hair_length_m ?? (member.hair_detail==='legacy'?undefined:props.hairLengthM)}
                onHairPreviewCount={index===0?props.onHairPreviewCount:undefined}
                facialControls={resolveFacialControls(inheritFacialFields(props.facialControls?facialControlFields(props.facialControls):{},member))}
                onFacialPreviewReport={index===0?props.onFacialPreviewReport:undefined}
                beard={index === 0 ? props.beard : member.beard ?? 'none'}
                beardColor={index === 0 ? props.beardColor : member.beard_color ?? '#1b1410'}
                eyeColor={index === 0 ? props.eyeColor : member.eye_color ?? '#3d5c4a'}
                wardrobe={index === 0 ? props.wardrobe : member.wardrobe}
                wind={props.wind}
                weather={props.weather}
                sequence={props.sequence}
                posture={index === 0 ? props.posture : member.posture}
                gait={index === 0 ? props.gait : member.gait}
                life={props.life}
                jawOpen={props.jawOpen}
                pose={index === 0 ? props.pose : member.pose}
                presentation={presentation}
              />
            </group>
          ))
        : (
          <Humanoid
            morphs={props.morphs}
            outfit={props.outfit}
            outfitColor={props.outfitColor}
            skinHex={props.skinHex}
            clip={props.clip}
            playing={props.playing}
            time={props.time}
            look={props.look}
            hair={props.hair}
            hairColor={props.hairColor}
            hairDensity={props.hairDensity}
            hairPresent={props.hairPresent}
            hairDetail={props.hairDetail}
            hairLengthM={props.hairLengthM}
            onHairPreviewCount={props.onHairPreviewCount}
            facialControls={props.facialControls}
            onFacialPreviewReport={props.onFacialPreviewReport}
            beard={props.beard}
            beardColor={props.beardColor}
            eyeColor={props.eyeColor}
            wardrobe={props.wardrobe}
            wind={props.wind}
            weather={props.weather}
            sequence={props.sequence}
            posture={props.posture}
            gait={props.gait}
            life={props.life}
            jawOpen={props.jawOpen}
            pose={props.pose}
            presentation={presentation}
          />
        )}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[travel[0], 0, travel[1]]} receiveShadow>
        <circleGeometry args={[16, 72]} />
        {plate ? <shadowMaterial transparent opacity={0.42} /> : <meshStandardMaterial color={floor} roughness={props.lighting.preset === 'rainy_dusk' ? 0.28 : 0.9} />}
      </mesh>
      <ContactShadows opacity={plate ? 0.78 : 0.62} scale={8} blur={1.05} far={1.8} position={[travel[0], 0.012, travel[1]]} />
      {presentation !== 'normal' ? (
        <mesh position={[travel[0], 2.1, travel[1] - 2.35]} receiveShadow>
          <planeGeometry args={[8.5, 4.4]} />
          <meshStandardMaterial
            color={presentation === 'silhouette' ? '#fff6e8' : '#e4d9c8'}
            emissive={presentation === 'silhouette' ? '#f3e2c4' : '#000000'}
            emissiveIntensity={presentation === 'silhouette' ? 1.35 : 0}
            roughness={0.92}
          />
        </mesh>
      ) : null}
      {presentation === 'normal' && !plate ? <Grid args={[18, 18]} cellSize={0.25} sectionSize={1} fadeDistance={16} cellColor="#2a3344" sectionColor="#3d4c66" position={[travel[0], 0.001, travel[1]]} /> : null}
      <OrbitControls
        enabled={props.orbitEnabled && !props.playing}
        target={presentation === 'shadow_only' ? shadowFrame(props.lighting.sun).target : [travel[0], targetY, travel[1]]}
        minDistance={1.4}
        maxDistance={presentation === 'shadow_only' ? 12 : 8}
        maxPolarAngle={Math.PI * 0.49}
      />
      {props.dof ? (
        <EffectComposer>
          <DepthOfField focusDistance={0.015} focalLength={0.04} bokehScale={Math.max(0.6, 2.4 / props.fstop)} height={480} />
        </EffectComposer>
      ) : null}
      <LookOverlay look={props.look} />
    </>
  );
}
