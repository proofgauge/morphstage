import { Canvas } from '@react-three/fiber';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { DEFAULT_SCENE, parseScene, sampleMorphs, sceneSkinHex, type SceneDocument } from './contract/scene';
import { inheritHairFields, resolveHairControls, nativeStrandCount, nativeRenderAllowed, presetHairLength, HAIR_LENGTH_MIN_M, HAIR_LENGTH_MAX_M, type HairDetail } from './contract/hairControls';
import type { HairPreviewCount, FacialPreviewReport } from './humanoid/Humanoid';
import { FACIAL_REGIONS, FACIAL_PROFILES, facialControlPatch, facialPreviewKey, inheritFacialFields, resolveFacialControls, type FacialControlFields, type FacialRegion, type FacialRegionControl } from './contract/facialControls';
import { hasFacialPreviewPack } from './wardrobe/facialPreview';
import { resetPlayback, tickPlayback } from './contract/playback';
import { samplePlate, type PlateSample } from './lighting/plate';
import { LIGHTING_LABELS, lightingForPreset } from './lighting/rig';
import { decodeLipEnvelope, sampleEnvelope } from './motion/life';
import { CompositionGuide, type GuideId } from './scene/CompositionGuide';
import { downloadBlob, exportCharacterGlb } from './export/glb';
import { loadGnmAsset } from './gnm/load';
import { AssetViewport } from './gnm/AssetViewport';
import { checkGnmReadiness, gnmReady, requestBodyGlb, type GnmReadiness } from './gnm/readiness';
import {
  ACCESSORIES,
  BEARD_STYLES,
  CLASSICAL_DRAPES,
  CLIPS,
  FABRICS,
  HAIR_STYLES,
  LIGHTING_PRESETS,
  LOOK_ERAS,
  LOOK_LABELS,
  METALS,
  MORPH_LABELS,
  MORPH_NAMES,
  OUTFIT_LABELS,
  OUTFITS,
  SKIN_HEX,
  SKIN_PRESETS,
  type LookId,
  type MorphName,
  type OutfitId,
  type SkinPreset,
} from './humanoid/morphs';
import { DEFAULT_GAIT, DEFAULT_POSTURE, type GaitState, type PostureState } from './motion/engine';
import { StudioScene } from './scene/StudioScene';
import { resolveWardrobe, type WardrobeState } from './wardrobe/build';
import { RoutePlanningPreview } from './scene/RoutePlanningPreview';
import athleticWalk from '../../../presets/athletic_walk.json';
import businessPortrait from '../../../presets/business_portrait.json';
import dramaticTrench from '../../../presets/dramatic_trench.json';
import elderlyCane from '../../../presets/elderly_cane_walk.json';
import hoodieGame from '../../../presets/hoodie_game_export.json';
import limpGait from '../../../presets/limp_gait.json';
import studioTurntable from '../../../presets/studio_turntable.json';
import churchFresco from '../../../presets/church_fresco.json';
import byzantineIcon from '../../../presets/byzantine_icon.json';
import byzantineMosaic from '../../../presets/byzantine_mosaic.json';
import stainedGlass from '../../../presets/stained_glass.json';
import moonlitNight from '../../../presets/moonlit_night.json';
import sleepSupine from '../../../presets/sleep_supine.json';
import wakeUp from '../../../presets/wake_up.json';
import prayOrans from '../../../presets/pray_orans.json';
import shadowOnly from '../../../presets/shadow_only.json';
import silhouette from '../../../presets/backlit_silhouette.json';
import anatomicalFigure from '../../../presets/anatomical_figure.json';
import venusDrape from '../../../presets/venus_drape.json';

const PRESETS: { id: string; label: string; scene: SceneDocument }[] = [
  { id: 'studio_turntable', label: 'Studio turntable', scene: parseScene(studioTurntable) },
  { id: 'athletic_walk', label: 'Athletic walk', scene: parseScene(athleticWalk) },
  { id: 'business_portrait', label: 'Business portrait', scene: parseScene(businessPortrait) },
  { id: 'dramatic_trench', label: 'Dramatic trench', scene: parseScene(dramaticTrench) },
  { id: 'hoodie_game_export', label: 'Hoodie game export', scene: parseScene(hoodieGame) },
  { id: 'elderly_cane_walk', label: 'Elderly cane walk', scene: parseScene(elderlyCane) },
  { id: 'limp_gait', label: 'Limping gait', scene: parseScene(limpGait) },
  { id: 'church_fresco', label: '教会フレスコ', scene: parseScene(churchFresco) },
  { id: 'byzantine_icon', label: 'ビザンティン金地イコン', scene: parseScene(byzantineIcon) },
  { id: 'byzantine_mosaic', label: 'ビザンティン・モザイク', scene: parseScene(byzantineMosaic) },
  { id: 'stained_glass', label: 'ゴシック・ステンドグラス', scene: parseScene(stainedGlass) },
  { id: 'moonlit_night', label: '月明かりの夜', scene: parseScene(moonlitNight) },
  { id: 'sleep_supine', label: '仰向けで眠る', scene: parseScene(sleepSupine) },
  { id: 'wake_up', label: '起き上がる', scene: parseScene(wakeUp) },
  { id: 'pray_orans', label: 'オランスの祈り', scene: parseScene(prayOrans) },
  { id: 'shadow_only', label: '影だけの演出', scene: parseScene(shadowOnly) },
  { id: 'backlit_silhouette', label: '逆光シルエット', scene: parseScene(silhouette) },
  { id: 'anatomical_figure', label: '解剖彫刻の人体', scene: parseScene(anatomicalFigure) },
  { id: 'venus_drape', label: 'ヴィーナスの腰布', scene: parseScene(venusDrape) },
];

const JOINT_CONTROLS = ['hips', 'spine_1', 'spine_2', 'neck', 'head', 'left_arm', 'right_arm', 'left_elbow', 'right_elbow', 'left_leg', 'right_leg', 'left_knee', 'right_knee'] as const;
const JOINT_LABELS: Record<(typeof JOINT_CONTROLS)[number], string> = {
  hips: '骨盤',
  spine_1: '腰椎',
  spine_2: '胸椎',
  neck: '首',
  head: '頭',
  left_arm: '左腕',
  right_arm: '右腕',
  left_elbow: '左肘',
  right_elbow: '右肘',
  left_leg: '左股',
  right_leg: '右股',
  left_knee: '左ひざ',
  right_knee: '右ひざ',
};

const JOINT_FLEX: Record<(typeof JOINT_CONTROLS)[number], [number, number]> = {
  hips: [-25, 80],
  spine_1: [-15, 25],
  spine_2: [-15, 30],
  neck: [-30, 40],
  head: [-30, 35],
  left_arm: [-50, 170],
  right_arm: [-50, 170],
  left_elbow: [0, 150],
  right_elbow: [0, 150],
  left_leg: [-25, 120],
  right_leg: [-25, 120],
  left_knee: [0, 150],
  right_knee: [0, 150],
};

const POSTURE_LABELS: Record<keyof PostureState, { en: string; ja: string }> = {
  lumbar_bend: { en: 'Lumbar bend', ja: '腰の曲がり' },
  thoracic_stoop: { en: 'Thoracic stoop', ja: '背中の丸み' },
  pelvic_tilt: { en: 'Pelvic tilt', ja: '骨盤の傾き' },
  knee_flex_l: { en: 'Left knee', ja: '左ひざ' },
  knee_flex_r: { en: 'Right knee', ja: '右ひざ' },
};

function cloneScene(scene: SceneDocument): SceneDocument {
  return parseScene(JSON.parse(JSON.stringify(scene)));
}

export default function App() {
  const [scene, setScene] = useState<SceneDocument>(() => cloneScene(PRESETS[0].scene));
  const [hairPreviewCount,setHairPreviewCount]=useState<HairPreviewCount|null>(null);
  const [facialPack,setFacialPack]=useState<'loading'|'ready'|'missing'>('loading');
  const [facialPreview,setFacialPreview]=useState<FacialPreviewReport|null>(null);
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [orbitEnabled, setOrbitEnabled] = useState(true);
  const [status, setStatus] = useState('Scene JSON editable');
  const fileRef = useRef<HTMLInputElement>(null);
  const audioRef = useRef<HTMLInputElement>(null);
  const playback = useRef(resetPlayback(0, DEFAULT_SCENE.animation.duration));
  const [lip, setLip] = useState<Float32Array | null>(null);
  const [plateUrl, setPlateUrl] = useState<string | null>(null);
  const [plate, setPlate] = useState<PlateSample | null>(null);
  const [assetState, setAssetState] = useState<GnmReadiness>({ phase: 'loading' });
  const [assetAttempt, setAssetAttempt] = useState(0);
  const [glbExporting, setGlbExporting] = useState(false);
  const glbBusy = useRef(false);
  const assetReady = gnmReady(assetState);

  useEffect(() => {
    let live = true;
    void checkGnmReadiness(async()=>{
      const loaded=await loadGnmAsset();
      if(live)setFacialPack(hasFacialPreviewPack(loaded)?'ready':'missing');
      return loaded;
    }).then((state) => {
      if (live) setAssetState(state);
    });
    return () => { live = false; };
  }, [assetAttempt]);

  const retryGnm = () => {
    if (assetState.phase !== 'error') return;
    setAssetState({ phase: 'loading' });
    setFacialPack('loading');
    setFacialPreview(null);
    setAssetAttempt((value) => value + 1);
  };

  const liveMorphs = useMemo(() => {
    if (playing && scene.animation.morph_keys && scene.animation.morph_keys.length > 0) {
      return sampleMorphs(scene.character.morphs, scene.animation.morph_keys, time);
    }
    return scene.character.morphs;
  }, [playing, scene.animation.morph_keys, scene.character.morphs, time]);

  const wardrobe = resolveWardrobe(
    scene.character.outfit,
    scene.character.outfit_color,
    scene.character.wardrobe,
    scene.character.gait?.cane_hand ?? 'right',
  );
  const posture = { ...DEFAULT_POSTURE, ...(scene.character.posture ?? {}) };
  const gait = { ...DEFAULT_GAIT, ...(scene.character.gait ?? {}) };

  // Every explicit timeline seek also resets fractional elapsed time and the
  // timestamp anchor, so a paused or replaced scene never inherits old ticks.
  const seekTime = useCallback((seconds: number, duration: number) => {
    playback.current = resetPlayback(seconds, duration);
    setTime(playback.current.elapsed);
    setPlaying(false);
  }, []);

  useEffect(() => {
    const { duration, fps } = scene.animation;
    playback.current = resetPlayback(playback.current.elapsed, duration);
    if (!playing) {
      // Keep the displayed frame on pause; clamp it only if duration changed.
      setTime((prev) => resetPlayback(prev, duration).elapsed);
      return;
    }
    let raf = 0;
    const tick = (now: number) => {
      const next = tickPlayback(playback.current, now, fps, duration);
      playback.current = next.clock;
      setTime(next.time);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [playing, scene.animation.duration, scene.animation.fps]);

  const updateMorph = (name: MorphName, value: number) => {
    setScene((prev) => ({
      ...prev,
      character: {
        ...prev.character,
        morphs: { ...prev.character.morphs, [name]: value },
      },
    }));
  };

  const updatePosture = (name: keyof PostureState, value: number) => {
    setScene((prev) => ({
      ...prev,
      character: {
        ...prev.character,
        posture: { ...DEFAULT_POSTURE, ...(prev.character.posture ?? {}), [name]: value },
      },
    }));
  };

  const updateGait = (patch: Partial<GaitState>) => {
    setScene((prev) => ({
      ...prev,
      character: {
        ...prev.character,
        gait: { ...DEFAULT_GAIT, ...(prev.character.gait ?? {}), ...patch },
      },
    }));
  };

  const updateWardrobe = (patch: Partial<WardrobeState>) => {
    setScene((prev) => ({
      ...prev,
      character: {
        ...prev.character,
        wardrobe: { ...resolveWardrobe(prev.character.outfit, prev.character.outfit_color, prev.character.wardrobe), ...patch },
      },
    }));
  };

  const toggleAccessory = (name: string) => {
    const current = wardrobe.accessories;
    const next = current.includes(name) ? current.filter((item) => item !== name) : [...current, name];
    updateWardrobe({ accessories: next });
  };

  const loadPreset = (id: string) => {
    const found = PRESETS.find((item) => item.id === id);
    if (!found) return;
    setScene(cloneScene(found.scene));
    seekTime(0, found.scene.animation.duration);
    setStatus(`Loaded ${found.label}`);
  };

  const scalpControls=resolveHairControls(scene.character);
  const shownHairFields=inheritHairFields(scene.character,scene.characters?.[0]??{});
  const shownScalpControls=resolveHairControls(shownHairFields);
  const updateScalp=(patch:Partial<SceneDocument['character']>)=>{
    setScene(prev=>({...prev,character:{...prev.character,...patch},
      characters:prev.characters?.map((member,i)=>i===0?{...member,...patch}:member)}));
  };
  const facialControls=resolveFacialControls(scene.character);
  const shownFacialControls=resolveFacialControls(inheritFacialFields(scene.character,scene.characters?.[0]??{}));
  const shownFaceReport=facialPreview?.key===facialPreviewKey(shownFacialControls)?facialPreview:null;
  const faceEditable=assetReady&&facialPack==='ready'&&shownFacialControls.detail==='native_strands';
  const updateFacial=(patch:FacialControlFields)=>{
    setScene(prev=>({...prev,character:{...prev.character,...patch},characters:prev.characters?.map((member,i)=>i===0?{...member,...patch}:member)}));
  };
  const updateFacialRegion=(region:FacialRegion,patch:Partial<FacialRegionControl>)=>{
    updateFacial(facialControlPatch(region,{...shownFacialControls.regions[region],...patch}));
  };
  const exportJson = () => {
    try { parseScene(scene); }
    catch(error){setStatus(error instanceof Error?error.message:'Invalid scene');return;}
    const blob = new Blob([JSON.stringify(scene, null, 2)], { type: 'application/json' });
    downloadBlob(blob, `${(scene.name || 'morphstage_scene').replace(/\s+/g, '_').toLowerCase()}.json`);
    setStatus('Scene JSON download requested');
  };

  const exportGlb = async () => {
    if (!assetReady || glbBusy.current) return;
    glbBusy.current = true;
    setGlbExporting(true);
    setStatus('Preparing static body GLB…');
    try {
      const result = await requestBodyGlb(assetState, () => exportCharacterGlb(
        scene.character.outfit,
        scene.character.morphs,
        scene.character.outfit_color,
        sceneSkinHex(scene),
      ), downloadBlob);
      setStatus(result);
    } finally {
      glbBusy.current = false;
      setGlbExporting(false);
    }
  };

  const onImport = useCallback(async (file: File) => {
    try {
      const text = await file.text();
      const parsed = parseScene(JSON.parse(text));
      setScene(parsed);
      seekTime(0, parsed.animation.duration);
      setStatus(`Imported ${file.name}`);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'Import failed');
    }
  }, [seekTime]);

  const addCameraKey = () => {
    setScene((prev) => {
      const lastKey = prev.camera.move[prev.camera.move.length - 1];
      return {
        ...prev,
        camera: {
          ...prev.camera,
          move: [
            ...prev.camera.move,
            {
              t: Number(time.toFixed(2)),
              orbit_deg: lastKey.orbit_deg,
              elevation_deg: lastKey.elevation_deg,
              distance: lastKey.distance,
            },
          ],
        },
      };
    });
  };

  const addMorphKey = () => {
    setScene((prev) => ({
      ...prev,
      animation: {
        ...prev.animation,
        morph_keys: [
          ...(prev.animation.morph_keys ?? []),
          { t: Number(time.toFixed(2)), morphs: { ...prev.character.morphs } },
        ],
      },
    }));
  };

  const skinValue = SKIN_PRESETS.includes(scene.character.skin as SkinPreset)
    ? scene.character.skin
    : 'custom';

  return (
    <div className="studio">
      <header className="topbar">
        <div className="brand">
          <span className="mark">MS</span>
          <div>
            <strong>morphstage</strong>
            <small>proofgauge · GNM studio</small>
          </div>
        </div>
        <div className="top-actions">
          <label>
            Preset
            <select defaultValue="studio_turntable" onChange={(event) => loadPreset(event.target.value)}>
              {PRESETS.map((preset) => (
                <option key={preset.id} value={preset.id}>
                  {preset.label}
                </option>
              ))}
            </select>
          </label>
          <button type="button" onClick={() => fileRef.current?.click()}>
            Import JSON
          </button>
          <button type="button" onClick={exportJson}>
            Export JSON
          </button>
          <button
            type="button"
            className="primary"
            disabled={!assetReady || glbExporting}
            aria-label="Export static body GLB, without wardrobe, rig or animation"
            onClick={() => void exportGlb()}
          >
            {glbExporting ? 'Preparing body GLB…' : 'Export body GLB'}
          </button>
          <input
            ref={fileRef}
            type="file"
            accept="application/json"
            hidden
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void onImport(file);
              event.target.value = '';
            }}
          />
        </div>
      </header>

      <div className="workspace">
        <aside className="panel left">
          <h2>Character / キャラクター</h2>
          {MORPH_NAMES.map((name) => (
            <label key={name} className="slider">
              <span>
                {MORPH_LABELS[name].en}
                <em>{MORPH_LABELS[name].ja}</em>
              </span>
              <input
                type="range"
                min={0}
                max={1}
                step={0.01}
                value={scene.character.morphs[name]}
                onChange={(event) => updateMorph(name, Number(event.target.value))}
              />
              <b>{scene.character.morphs[name].toFixed(2)}</b>
            </label>
          ))}

          <h2>Posture / 姿勢</h2>
          {(Object.keys(POSTURE_LABELS) as (keyof PostureState)[]).map((name) => (
            <label key={name} className="slider">
              <span>
                {POSTURE_LABELS[name].en}
                <em>{POSTURE_LABELS[name].ja}</em>
              </span>
              <input
                type="range"
                min={0}
                max={1}
                step={0.01}
                value={posture[name]}
                onChange={(event) => updatePosture(name, Number(event.target.value))}
              />
              <b>{posture[name].toFixed(2)}</b>
            </label>
          ))}
          <h2>Joints / 関節</h2>
          {JOINT_CONTROLS.map((name) => {
            const limits = JOINT_FLEX[name];
            const value = scene.character.pose?.[name]?.flex ?? 0;
            return (
              <label key={name} className="slider">
                <span>
                  {name}
                  <em>{JOINT_LABELS[name]}</em>
                </span>
                <input
                  type="range"
                  min={limits[0]}
                  max={limits[1]}
                  step={1}
                  value={value}
                  onChange={(event) =>
                    setScene((prev) => ({
                      ...prev,
                      character: {
                        ...prev.character,
                        pose: { ...(prev.character.pose ?? {}), [name]: { ...(prev.character.pose?.[name] ?? {}), flex: Number(event.target.value) } },
                      },
                    }))
                  }
                />
                <b>{value.toFixed(0)}°</b>
              </label>
            );
          })}

          <h2>Gait / 歩行</h2>
          <label className="field">
            Limp side
            <select value={gait.limp_side} onChange={(event) => updateGait({ limp_side: event.target.value as GaitState['limp_side'] })}>
              <option value="none">none</option>
              <option value="left">left / 左</option>
              <option value="right">right / 右</option>
            </select>
          </label>
          <label className="slider">
            <span>
              Limp bias
              <em>跛行の強さ</em>
            </span>
            <input type="range" min={0} max={1} step={0.01} value={gait.limp_bias} onChange={(event) => updateGait({ limp_bias: Number(event.target.value) })} />
            <b>{gait.limp_bias.toFixed(2)}</b>
          </label>
          <label className="slider">
            <span>
              Hip drop
              <em>骨盤の落ち</em>
            </span>
            <input type="range" min={0} max={1} step={0.01} value={gait.hip_drop} onChange={(event) => updateGait({ hip_drop: Number(event.target.value) })} />
            <b>{gait.hip_drop.toFixed(2)}</b>
          </label>
          <label className="slider">
            <span>
              Stride compensation
              <em>歩幅の代償</em>
            </span>
            <input
              type="range"
              min={0}
              max={1}
              step={0.01}
              value={gait.stride_compensation}
              onChange={(event) => updateGait({ stride_compensation: Number(event.target.value) })}
            />
            <b>{gait.stride_compensation.toFixed(2)}</b>
          </label>
          <label className="field">
            Cane hand
            <select value={gait.cane_hand} onChange={(event) => updateGait({ cane_hand: event.target.value as GaitState['cane_hand'] })}>
              <option value="left">left / 左</option>
              <option value="right">right / 右</option>
            </select>
          </label>

          <h2>Outfit / 衣装</h2>
          <div className="outfit-grid">
            {OUTFITS.map((outfit) => (
              <button
                key={outfit}
                type="button"
                className={scene.character.outfit === outfit ? 'chip active' : 'chip'}
                onClick={() =>
                  setScene((prev) => {
                    const nextOutfit = outfit as OutfitId;
                    const defaults = resolveWardrobe(nextOutfit, '');
                    return {
                      ...prev,
                      character: {
                        ...prev.character,
                        outfit: nextOutfit,
                        outfit_color: defaults.primary,
                        wardrobe: defaults,
                      },
                    };
                  })
                }
              >
                {OUTFIT_LABELS[outfit].ja}
              </button>
            ))}
          </div>
          <label className="field">
            Outfit color
            <input
              type="color"
              value={scene.character.outfit_color}
              onChange={(event) =>
                setScene((prev) => ({
                  ...prev,
                  character: {
                    ...prev.character,
                    outfit_color: event.target.value,
                    wardrobe: {
                      ...resolveWardrobe(prev.character.outfit, prev.character.outfit_color, prev.character.wardrobe),
                      primary: event.target.value,
                    },
                  },
                }))
              }
            />
          </label>
          <label className="slider">
            <span>Hem / 裾丈</span>
            <input type="range" min={0} max={1} step={0.01} value={wardrobe.hem_length} onChange={(event) => updateWardrobe({ hem_length: Number(event.target.value) })} />
            <b>{wardrobe.hem_length.toFixed(2)}</b>
          </label>
          <label className="slider">
            <span>Sleeve / 袖丈</span>
            <input type="range" min={0} max={1} step={0.01} value={wardrobe.sleeve_length} onChange={(event) => updateWardrobe({ sleeve_length: Number(event.target.value) })} />
            <b>{wardrobe.sleeve_length.toFixed(2)}</b>
          </label>
          <label className="slider">
            <span>Fold depth / 襞の深さ</span>
            <input type="range" min={0} max={1} step={0.01} value={wardrobe.drape} onChange={(event) => updateWardrobe({ drape: Number(event.target.value) })} />
            <b>{wardrobe.drape.toFixed(2)}</b>
          </label>
          <label className="field">
            Fabric
            <select value={wardrobe.fabric} onChange={(event) => updateWardrobe({ fabric: event.target.value })}>
              {FABRICS.map((fabric) => (
                <option key={fabric} value={fabric}>
                  {fabric}
                </option>
              ))}
            </select>
          </label>
          {CLASSICAL_DRAPES.includes(scene.character.outfit) && (
            <div className="outfit-grid">
              <button
                type="button"
                className={wardrobe.modesty_mode === 'classical' ? 'chip active' : 'chip'}
                onClick={() => updateWardrobe({ modesty_mode: 'classical', safe_mode: 'classical' })}
              >
                古典 / Classical
              </button>
              <button
                type="button"
                className={wardrobe.modesty_mode === 'youtube_safe' ? 'chip active' : 'chip'}
                onClick={() => updateWardrobe({ modesty_mode: 'youtube_safe', safe_mode: 'youtube_safe' })}
              >
                YouTube-safe
              </button>
            </div>
          )}
          <div className="color-row">
            <label>
              Primary
              <input type="color" value={wardrobe.primary} onChange={(event) => updateWardrobe({ primary: event.target.value })} />
            </label>
            <label>
              Secondary
              <input type="color" value={wardrobe.secondary} onChange={(event) => updateWardrobe({ secondary: event.target.value })} />
            </label>
            <label>
              Trim
              <input type="color" value={wardrobe.trim} onChange={(event) => updateWardrobe({ trim: event.target.value })} />
            </label>
          </div>
          <div className="outfit-grid">
            {ACCESSORIES.map((item) => (
              <button key={item} type="button" className={wardrobe.accessories.includes(item) ? 'chip active' : 'chip'} onClick={() => toggleAccessory(item)}>
                {item}
              </button>
            ))}
          </div>
          <label className="field">
            Metal
            <select value={wardrobe.metal} onChange={(event) => updateWardrobe({ metal: event.target.value, accessory_color: METALS[event.target.value] })}>
              {Object.keys(METALS).map((metal) => (
                <option key={metal} value={metal}>
                  {metal}
                </option>
              ))}
            </select>
          </label>
          <div className="color-row">
            <label>
              Accessory
              <input type="color" value={wardrobe.accessory_color} onChange={(event) => updateWardrobe({ accessory_color: event.target.value })} />
            </label>
            <label>
              Leather
              <input type="color" value={wardrobe.leather_color} onChange={(event) => updateWardrobe({ leather_color: event.target.value })} />
            </label>
          </div>

          <h2>Hair & face / 髪・顔</h2>
          <label className="field">
            <span>Scalp hair visible / 髪の表示</span>
            <input type="checkbox" checked={shownScalpControls.present} onChange={event=>updateScalp({hair_present:event.target.checked})} />
          </label>
          <label className="field">
            Hair detail / 髪の詳細度
            <select value={shownScalpControls.detail} onChange={event=>{
              const detail=event.target.value as HairDetail;
              updateScalp(detail==='legacy'?{hair_detail:detail,hair_length_m:undefined}:{hair_detail:detail});
            }}>
              <option value="legacy">Legacy cards</option>
              <option value="native_strands" disabled={!nativeRenderAllowed(scene.render)}>Native strands (experimental offline)</option>
            </select>
          </label>
          <label className="field">
            <span>Hair density / 密度: {Math.round(shownScalpControls.density*100)}%</span>
            <input type="range" min="0" max="1" step=".01" value={shownScalpControls.density} disabled={!shownScalpControls.present}
              onChange={event=>updateScalp({hair_density:Number(event.target.value)})} />
          </label>
          <label className="field">
            <span>Native nominal length / 長さ: {Math.round((shownScalpControls.lengthM??presetHairLength(shownHairFields.hair??'short_textured'))*1000)} mm</span>
            <input type="range" min={HAIR_LENGTH_MIN_M} max={HAIR_LENGTH_MAX_M} step=".001"
              value={shownScalpControls.lengthM??presetHairLength(shownHairFields.hair??'short_textured')}
              disabled={!shownScalpControls.present||shownScalpControls.detail!=='native_strands'}
              onChange={event=>updateScalp({hair_length_m:Number(event.target.value)})} />
          </label>
          <button type="button" disabled={shownScalpControls.lengthM===undefined} onClick={()=>updateScalp({hair_length_m:undefined})}>Use preset hair length</button>
          <p className="hint">
            First shown character: {shownScalpControls.present?
              hairPreviewCount?`${hairPreviewCount.count.toLocaleString()} ${hairPreviewCount.kind==='groom_clumps'?'preview clumps':hairPreviewCount.kind==='legacy_cards'?'legacy cards':'visible hair items'}`:'preview not measured yet':'hair hidden'}.
            {' '}Requested offline native strands: {nativeStrandCount(shownScalpControls).toLocaleString()}.
            {' '}Density 0 retains the legacy minimum when on; switch visibility off to remove hair.
            Native mode is Cycles PNG/MP4 only. Studio shows lightweight clumps, not actual strand/contact motion; GLB remains body-only.
          </p>
          <label className="field">
            Hair
            <select
              value={shownHairFields.hair ?? 'short_textured'}
              onChange={(event) => updateScalp({hair:event.target.value})}
            >
              {HAIR_STYLES.map((style) => (
                <option key={style} value={style}>
                  {style}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            Legacy offline beard preset (not shown in Studio)
            <select
              disabled={shownFacialControls.detail==='native_strands'}
              value={scene.character.beard ?? 'none'}
              onChange={(event) => setScene((prev) => ({ ...prev, character: { ...prev.character, beard: event.target.value } }))}
            >
              {BEARD_STYLES.map((style) => (
                <option key={style} value={style}>
                  {style}
                </option>
              ))}
            </select>
          </label>
          <div className="color-row">
            <label>
              Hair
              <input
                type="color"
                value={shownHairFields.hair_color ?? '#1b1410'}
                onChange={(event) => updateScalp({hair_color:event.target.value})}
              />
            </label>
            <label>
              Beard
              <input
                type="color"
                value={scene.character.beard_color ?? '#1b1410'}
                disabled={shownFacialControls.detail==='native_strands'}
                onChange={(event) => setScene((prev) => ({ ...prev, character: { ...prev.character, beard_color: event.target.value } }))}
              />
            </label>
            <label>
              Iris
              <input
                type="color"
                value={scene.character.eye_color ?? '#3d5c4a'}
                onChange={(event) => setScene((prev) => ({ ...prev, character: { ...prev.character, eye_color: event.target.value } }))}
              />
            </label>
          </div>
          <h3>Semantic facial groom / 眉・顎ひげ・口ひげ</h3>
          <label className="field">
            Facial groom mode
            <select value={shownFacialControls.detail} onChange={event=>updateFacial({facial_groom_detail:event.target.value==='native_strands'?'native_strands':'legacy'})}>
              <option value="legacy">Legacy (unchanged)</option>
              <option value="native_strands" disabled={!assetReady||facialPack!=='ready'||!nativeRenderAllowed(scene.render)}>Semantic facial preview (experimental)</option>
            </select>
          </label>
          <p className="hint" role="status">
            {!assetReady?'Body asset not ready; facial preview unavailable.':facialPack!=='ready'
              ?'Unsupported: compatible facial semantic extension missing. Re-export verified local GNM with --facial-groom-masks; no guessed or legacy stand-in geometry.'
              :"Compatible facial semantic extension decoded. This checks structure/compatibility, not the pack's independent provenance; use the verified local exporter."}
            {' '}Edits apply to the primary and first shown actor; other actors inheriting these fields also update. Counts refer to the first shown actor only. Studio renders reduced source-bound guide ribbons, not native strands or collision-validated hair.
            {' '}Offline native facial rendering is experimental and requires the compatible pack and region contact checks. Studio counts estimate native requests from the loaded neutral semantic area; GLB is body-only.
          </p>
          {shownFaceReport?.state==='unsupported'&&<p role="alert" className="asset-error">Facial preview unavailable: {shownFaceReport.reason}</p>}
          {shownFaceReport?.state==='hidden'&&<p className="hint">Facial guide ribbons hidden in the selected anatomical/sculpture look.</p>}
          {FACIAL_REGIONS.map(region=>{
            const profile=FACIAL_PROFILES[region],control=shownFacialControls.regions[region];
            return <fieldset key={region} disabled={!faceEditable}>
              <legend>{profile.label}</legend>
              <label className="field">
                <span>Visible</span><input type="checkbox" checked={control.present} onChange={e=>updateFacialRegion(region,{present:e.target.checked})} />
              </label>
              <label className="field">
                <span>Density: {Math.round(control.density*100)}%</span>
                <input type="range" min={0} max={1} step={.01} value={control.density} disabled={!control.present} onChange={e=>updateFacialRegion(region,{density:Number(e.target.value)})}/>
              </label>
              <label className="field">
                <span>Nominal length: {(control.length_m*1000).toFixed(1)} mm</span>
                <input type="range" min={profile.minimum} max={profile.maximum} step={.0005} value={control.length_m} disabled={!control.present} onChange={e=>updateFacialRegion(region,{length_m:Number(e.target.value)})}/>
              </label>
              <label className="field">Color<input type="color" value={control.color} disabled={!control.present} onChange={e=>updateFacialRegion(region,{color:e.target.value})}/></label>
              <p className="hint">{shownFaceReport?.state==='ready'||shownFaceReport?.state==='off'
                ?`${shownFaceReport.counts[region]} rendered preview guides / ${shownFaceReport.requested[region]} estimated requested native strands`
                :'Preview not measured or unsupported.'} Density zero removes the region.</p>
            </fieldset>;
          })}
          <div className="skin-row">
            {SKIN_PRESETS.map((skin) => (
              <button
                key={skin}
                type="button"
                className={skinValue === skin ? 'swatch active' : 'swatch'}
                style={{ background: SKIN_HEX[skin] }}
                title={skin}
                onClick={() =>
                  setScene((prev) => ({
                    ...prev,
                    character: { ...prev.character, skin, skin_hex: SKIN_HEX[skin] },
                  }))
                }
              />
            ))}
            <input
              type="color"
              value={sceneSkinHex(scene)}
              onChange={(event) =>
                setScene((prev) => ({
                  ...prev,
                  character: { ...prev.character, skin: event.target.value, skin_hex: event.target.value },
                }))
              }
            />
          </div>
        </aside>

        <main className="viewport">
          <AssetViewport state={assetState} onRetry={retryGnm}>
          <Canvas shadows="soft" gl={{ preserveDrawingBuffer: true, antialias: true }} camera={{ position: [0.35, 1.12, 4.6], fov: 30, near: 0.05, far: 40 }}>
            <StudioScene
              morphs={liveMorphs}
              outfit={scene.character.outfit}
              outfitColor={scene.character.outfit_color}
              skinHex={sceneSkinHex(scene)}
              clip={scene.animation.clip}
              playing={playing}
              time={time}
              look={scene.look ?? 'photoreal'}
              hair={scene.character.hair ?? 'short_textured'}
              hairColor={scene.character.hair_color ?? '#1b1410'}
              hairDensity={scalpControls.density}
              hairPresent={scalpControls.present}
              hairDetail={scalpControls.detail}
              hairLengthM={scalpControls.lengthM}
              onHairPreviewCount={setHairPreviewCount}
              facialControls={facialControls}
              onFacialPreviewReport={setFacialPreview}
              beard={scene.character.beard ?? 'none'}
              beardColor={scene.character.beard_color ?? '#1b1410'}
              eyeColor={scene.character.eye_color ?? '#3d5c4a'}
              wardrobe={scene.character.wardrobe}
              wind={scene.wind}
              weather={scene.weather}
              sequence={scene.animation.sequence}
              posture={scene.character.posture}
              gait={scene.character.gait}
              focalMm={scene.camera.focal_mm}
              dof={scene.camera.dof}
              fstop={scene.camera.fstop}
              lighting={scene.lighting}
              cameraKeys={scene.camera.move}
              orbitEnabled={orbitEnabled}
              life={scene.animation.life}
              jawOpen={lip && scene.animation.lip_sync !== false ? sampleEnvelope(lip, time, scene.animation.fps) : undefined}
              cast={scene.characters}
              skinFor={(member) => sceneSkinHex({ ...scene, character: member })}
              pose={scene.character.pose}
              presentation={scene.stage?.presentation ?? 'normal'}
              backgroundUrl={plateUrl}
              plateLight={plate ? { sky: plate.sky, ground: plate.ground } : null}
              plateExposure={plate ? plate.exposure * 0.65 : 0}
              lightWrap={scene.stage?.light_wrap ?? 0.35}
            />
          </Canvas>
          <CompositionGuide guide={(scene.composition?.guide ?? 'none') as GuideId} visible={Boolean(scene.composition?.visible)} />
          <div className="viewport-hud">
            <span>{scene.camera.focal_mm.toFixed(0)} mm</span>
            <span>{LOOK_LABELS[(scene.look ?? 'photoreal') as LookId]?.ja ?? scene.look}</span>
            <span>{playing ? 'PLAY' : 'LIVE'}</span>
          </div>
          </AssetViewport>
        </main>

        <aside className="panel right">
          <h2>Look / 画風</h2>
          {LOOK_ERAS.map((era) => (
            <div key={era.era}>
              <p className="era">
                {era.eraJa} · {era.era}
              </p>
              <div className="outfit-grid">
                {era.looks.map((look) => (
                  <button
                    key={look}
                    type="button"
                    className={(scene.look ?? 'photoreal') === look ? 'chip active' : 'chip'}
                    onClick={() =>
                      setScene((prev) => {
                        const material = look === 'photoreal' || look === 'ecorche' || look === 'sculpture_marble' || look === 'sculpture_bronze';
                        const studioLight = prev.lighting.preset === 'three_point' || prev.lighting.preset === 'clean_studio' || prev.lighting.preset === 'soft_daylight' || prev.lighting.preset === 'studio_highkey';
                        const carried = !studioLight;
                        const preset =
                          look === 'baroque'
                            ? 'caravaggio_candle'
                            : look === 'stained_glass'
                              ? 'cathedral_glass'
                              : look === 'byzantine_icon' || look === 'byzantine_mosaic' || look === 'fresco'
                                ? 'soft_daylight'
                                : material && carried
                                  ? 'three_point'
                                  : null;
                        const lighting = preset
                          ? { ...lightingForPreset(preset, prev.lighting.hdri_strength), sun: prev.lighting.sun }
                          : prev.lighting;
                        return { ...prev, look, character: { ...prev.character, look }, lighting };
                      })
                    }
                  >
                    {LOOK_LABELS[look].ja}
                  </button>
                ))}
              </div>
            </div>
          ))}

          <h2>Camera / カメラ</h2>
          <label className="slider">
            <span>Focal length</span>
            <input
              type="range"
              min={18}
              max={135}
              step={1}
              value={scene.camera.focal_mm}
              onChange={(event) =>
                setScene((prev) => ({
                  ...prev,
                  camera: { ...prev.camera, focal_mm: Number(event.target.value) },
                }))
              }
            />
            <b>{scene.camera.focal_mm}mm</b>
          </label>
          <label className="slider">
            <span>Orbit</span>
            <input
              type="range"
              min={-180}
              max={180}
              step={1}
              value={scene.camera.move[0]?.orbit_deg ?? 18}
              onChange={(event) => {
                const orbit = Number(event.target.value);
                setScene((prev) => ({
                  ...prev,
                  camera: {
                    ...prev.camera,
                    move: prev.camera.move.map((key, index) => (index === 0 ? { ...key, orbit_deg: orbit } : key)),
                  },
                }));
              }}
            />
            <b>{(scene.camera.move[0]?.orbit_deg ?? 0).toFixed(0)}°</b>
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={scene.camera.dof}
              onChange={(event) =>
                setScene((prev) => ({
                  ...prev,
                  camera: { ...prev.camera, dof: event.target.checked },
                }))
              }
            />
            Depth of field
          </label>
          <label className="check">
            <input type="checkbox" checked={orbitEnabled} onChange={(event) => setOrbitEnabled(event.target.checked)} />
            Viewport orbit
          </label>

          <h2>Lighting / 照明</h2>
          <div className="outfit-grid">
            {LIGHTING_PRESETS.map((preset) => (
              <button
                key={preset}
                type="button"
                className={scene.lighting.preset === preset ? 'chip active' : 'chip'}
                onClick={() =>
                  setScene((prev) => ({
                    ...prev,
                    lighting: lightingForPreset(preset, prev.lighting.hdri_strength),
                    weather:
                      preset === 'rainy_dusk'
                        ? { ...prev.weather, rain_intensity: Math.max(prev.weather?.rain_intensity ?? 0, 0.7), wetness: Math.max(prev.weather?.wetness ?? 0, 0.4) }
                        : prev.weather,
                    stage: {
                      preset:
                        preset === 'moonlit_night'
                          ? 'moonlit'
                          : preset === 'cathedral_glass'
                            ? 'cathedral'
                            : preset === 'caravaggio_candle'
                              ? 'candlelit'
                              : preset === 'golden_hour'
                                ? 'golden_hour'
                                : preset === 'rainy_dusk'
                                  ? 'rainy_cobblestone'
                                  : 'clean_studio',
                      presentation: prev.stage?.presentation ?? 'normal',
                    },
                  }))
                }
              >
                {LIGHTING_LABELS[preset].ja}
              </button>
            ))}
          </div>
          <label className="slider">
            <span>
              Sun azimuth
              <em>日の方位</em>
            </span>
            <input
              type="range"
              min={0}
              max={360}
              step={1}
              value={scene.lighting.sun.azimuth_deg}
              onChange={(event) =>
                setScene((prev) => ({ ...prev, lighting: { ...prev.lighting, sun: { ...prev.lighting.sun, azimuth_deg: Number(event.target.value) } } }))
              }
            />
            <b>{scene.lighting.sun.azimuth_deg.toFixed(0)}°</b>
          </label>
          <label className="slider">
            <span>
              Sun elevation
              <em>日の高さ</em>
            </span>
            <input
              type="range"
              min={0}
              max={90}
              step={1}
              value={scene.lighting.sun.elevation_deg}
              onChange={(event) =>
                setScene((prev) => ({ ...prev, lighting: { ...prev.lighting, sun: { ...prev.lighting.sun, elevation_deg: Number(event.target.value) } } }))
              }
            />
            <b>{scene.lighting.sun.elevation_deg.toFixed(0)}°</b>
          </label>
          <label className="slider">
            <span>
              Key intensity
              <em>主光の強さ</em>
            </span>
            <input
              type="range"
              min={0}
              max={4}
              step={0.01}
              value={scene.lighting.sun.intensity}
              onChange={(event) =>
                setScene((prev) => ({ ...prev, lighting: { ...prev.lighting, sun: { ...prev.lighting.sun, intensity: Number(event.target.value) } } }))
              }
            />
            <b>{scene.lighting.sun.intensity.toFixed(2)}</b>
          </label>
          <label className="slider">
            <span>
              Color temperature
              <em>色温度</em>
            </span>
            <input
              type="range"
              min={1800}
              max={10000}
              step={50}
              value={scene.lighting.sun.temperature_k}
              onChange={(event) =>
                setScene((prev) => ({ ...prev, lighting: { ...prev.lighting, sun: { ...prev.lighting.sun, temperature_k: Number(event.target.value) } } }))
              }
            />
            <b>{scene.lighting.sun.temperature_k.toFixed(0)}K</b>
          </label>
          <label className="slider">
            <span>
              Exposure
              <em>露出</em>
            </span>
            <input
              type="range"
              min={-2}
              max={2}
              step={0.01}
              value={scene.lighting.exposure}
              onChange={(event) => setScene((prev) => ({ ...prev, lighting: { ...prev.lighting, exposure: Number(event.target.value) } }))}
            />
            <b>{scene.lighting.exposure.toFixed(2)}</b>
          </label>
          <label className="slider">
            <span>
              Shadow lift
              <em>暗部の持ち上げ</em>
            </span>
            <input
              type="range"
              min={0}
              max={1}
              step={0.01}
              value={scene.lighting.shadow_lift}
              onChange={(event) => setScene((prev) => ({ ...prev, lighting: { ...prev.lighting, shadow_lift: Number(event.target.value) } }))}
            />
            <b>{scene.lighting.shadow_lift.toFixed(2)}</b>
          </label>
          <label className="slider">
            <span>
              Key-to-fill
              <em>明暗比</em>
            </span>
            <input
              type="range"
              min={1}
              max={16}
              step={0.1}
              value={scene.lighting.contrast_ratio}
              onChange={(event) => setScene((prev) => ({ ...prev, lighting: { ...prev.lighting, contrast_ratio: Number(event.target.value) } }))}
            />
            <b>{scene.lighting.contrast_ratio.toFixed(1)}:1</b>
          </label>

          <h2>Stage & cast / 舞台と人数</h2>
          <label className="check">
            <input
              type="checkbox"
              checked={Boolean(scene.characters && scene.characters.length > 1)}
              onChange={(event) =>
                setScene((prev) => {
                  if (!event.target.checked) return { ...prev, characters: undefined };
                  const second = {
                    ...prev.character,
                    id: 'partner',
                    outfit_color: '#8a4b3a',
                    placement: { x: 1.15, z: 0.1, yaw_deg: -18 },
                  };
                  return {
                    ...prev,
                    characters: [
                      { ...prev.character, id: 'hero', placement: { x: -0.7, z: 0, yaw_deg: 12 } },
                      second,
                    ],
                  };
                })
              }
            />
            Two characters / 二人
          </label>
          <label className="field">
            Composition
            <select
              value={scene.composition?.guide ?? 'none'}
              onChange={(event) =>
                setScene((prev) => ({
                  ...prev,
                  composition: { guide: event.target.value as GuideId, visible: event.target.value !== 'none' },
                }))
              }
            >
              <option value="none">none</option>
              <option value="thirds">thirds / 三分割</option>
              <option value="golden">golden / 黄金比</option>
              <option value="fibonacci">fibonacci</option>
              <option value="triangle">triangle / 三角構図</option>
              <option value="diagonal">diagonal / 対角線</option>
            </select>
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={Boolean(scene.composition?.visible)}
              onChange={(event) =>
                setScene((prev) => ({ ...prev, composition: { ...(prev.composition ?? { guide: 'thirds' }), visible: event.target.checked } }))
              }
            />
            Show guides / 構図ガイド
          </label>
          <div className="outfit-grid">
            {(
              [
                ['normal', '通常'],
                ['shadow_only', '影だけ'],
                ['silhouette', '逆光シルエット'],
              ] as const
            ).map(([mode, label]) => (
              <button
                key={mode}
                type="button"
                className={(scene.stage?.presentation ?? 'normal') === mode ? 'chip active' : 'chip'}
                onClick={() =>
                  setScene((prev) => ({
                    ...prev,
                    stage: { ...(prev.stage ?? {}), presentation: mode },
                    lighting:
                      mode === 'silhouette'
                        ? { ...prev.lighting, sun: { ...prev.lighting.sun, azimuth_deg: 180, elevation_deg: Math.max(18, prev.lighting.sun.elevation_deg) }, contrast_ratio: Math.max(prev.lighting.contrast_ratio, 8), shadow_lift: Math.min(prev.lighting.shadow_lift, 0.08) }
                        : prev.lighting,
                  }))
                }
              >
                {label}
              </button>
            ))}
          </div>

          <label className="field">
            Background plate / 背景プレート
            <input
              type="file"
              accept="image/*,video/*"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (!file) return;
                const url = URL.createObjectURL(file);
                setPlateUrl(url);
                setScene((prev) => ({ ...prev, stage: { ...(prev.stage ?? {}), background: file.name, match_background: true } }));
                void samplePlate(url).then((sample) => {
                  setPlate(sample);
                  setScene((prev) => ({
                    ...prev,
                    lighting: {
                      ...prev.lighting,
                      exposure: prev.lighting.exposure + sample.exposure * 0.35,
                      sun: { ...prev.lighting.sun, temperature_k: prev.lighting.sun.temperature_k * 0.35 + sample.temperature_k * 0.65 },
                    },
                  }));
                  setStatus(`Matched plate ${Math.round(sample.temperature_k)}K`);
                });
              }}
            />
          </label>
          <label className="field">
            Preview fps / プレビュー
            <select
              value={scene.animation.fps}
              onChange={(event) => setScene((prev) => ({ ...prev, animation: { ...prev.animation, fps: Number(event.target.value) } }))}
            >
              {[4, 8, 12, 24, 30, 60].map((fps) => (
                <option key={fps} value={fps}>
                  {fps} fps{fps <= 12 ? ' animatic' : ''}
                </option>
              ))}
            </select>
          </label>

          <h2>Wind & rain / 風と雨</h2>
          <label className="slider">
            <span>Wind strength</span>
            <input
              type="range"
              min={0}
              max={1}
              step={0.01}
              value={scene.wind?.strength ?? 0}
              onChange={(event) => setScene((prev) => ({ ...prev, wind: { ...prev.wind, strength: Number(event.target.value) } }))}
            />
            <b>{(scene.wind?.strength ?? 0).toFixed(2)}</b>
          </label>
          <label className="slider">
            <span>Wind direction</span>
            <input
              type="range"
              min={-180}
              max={180}
              step={1}
              value={scene.wind?.direction_deg ?? 40}
              onChange={(event) => setScene((prev) => ({ ...prev, wind: { ...prev.wind, direction_deg: Number(event.target.value) } }))}
            />
            <b>{scene.wind?.direction_deg ?? 40}°</b>
          </label>
          <label className="slider">
            <span>Rain</span>
            <input
              type="range"
              min={0}
              max={1}
              step={0.01}
              value={scene.weather?.rain_intensity ?? 0}
              onChange={(event) => setScene((prev) => ({ ...prev, weather: { ...prev.weather, rain_intensity: Number(event.target.value) } }))}
            />
            <b>{(scene.weather?.rain_intensity ?? 0).toFixed(2)}</b>
          </label>
          <label className="slider">
            <span>Wetness</span>
            <input
              type="range"
              min={0}
              max={1}
              step={0.01}
              value={scene.weather?.wetness ?? 0}
              onChange={(event) => setScene((prev) => ({ ...prev, weather: { ...prev.weather, wetness: Number(event.target.value) } }))}
            />
            <b>{(scene.weather?.wetness ?? 0).toFixed(2)}</b>
          </label>

          <h2>Life & voice / 生命感と声</h2>
          <label className="check">
            <input
              type="checkbox"
              checked={scene.animation.life?.blink !== false}
              onChange={(event) => setScene((prev) => ({ ...prev, animation: { ...prev.animation, life: { ...prev.animation.life, blink: event.target.checked } } }))}
            />
            Blink / まばたき
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={scene.animation.life?.saccade !== false}
              onChange={(event) => setScene((prev) => ({ ...prev, animation: { ...prev.animation, life: { ...prev.animation.life, saccade: event.target.checked } } }))}
            />
            Eye saccades / 視線
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={scene.animation.life?.breath !== false}
              onChange={(event) => setScene((prev) => ({ ...prev, animation: { ...prev.animation, life: { ...prev.animation.life, breath: event.target.checked } } }))}
            />
            Breath / 呼吸
          </label>
          <button type="button" onClick={() => audioRef.current?.click()}>
            Load WAV / MP3
          </button>
          <input
            ref={audioRef}
            type="file"
            accept="audio/wav,audio/mpeg,audio/mp3,.wav,.mp3"
            hidden
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (!file) return;
              void decodeLipEnvelope(file, scene.animation.fps, scene.animation.duration)
                .then((envelope) => {
                  setLip(envelope);
                  setScene((prev) => ({ ...prev, animation: { ...prev.animation, audio: file.name, lip_sync: true, clip: prev.animation.clip === 'idle' ? 'talk' : prev.animation.clip } }));
                  setStatus(`Lip-sync ${file.name}`);
                })
                .catch((error: unknown) => setStatus(error instanceof Error ? error.message : 'Audio decode failed'));
              event.target.value = '';
            }}
          />

          <h2>Animation / アニメ</h2>
          <label className="field">
            Clip
            <select
              value={scene.animation.clip}
              onChange={(event) => {
                const clip = event.target.value as SceneDocument['animation']['clip'];
                setScene((prev) => {
                  const next = {
                    ...prev,
                    animation: { ...prev.animation, clip },
                  };
                  if (clip === 'walk_cane') {
                    const accessories = prev.character.wardrobe?.accessories ?? [];
                    const prop = CLASSICAL_DRAPES.includes(prev.character.outfit)
                      ? 'staff'
                      : 'cane';
                    next.character = {
                      ...prev.character,
                      wardrobe: {
                        ...resolveWardrobe(prev.character.outfit, prev.character.outfit_color, prev.character.wardrobe),
                        accessories: accessories.includes('staff') || accessories.includes('cane') ? accessories : [...accessories, prop],
                      },
                    };
                  }
                  if (clip === 'limp' && (prev.character.gait?.limp_side ?? 'none') === 'none') {
                    next.character = {
                      ...next.character,
                      gait: { ...DEFAULT_GAIT, ...(prev.character.gait ?? {}), limp_side: 'right', limp_bias: 0.62, hip_drop: 0.5 },
                    };
                  }
                  if (clip === 'wake_up' || clip === 'get_up') {
                    next.animation = { ...next.animation, duration: Math.max(prev.animation.duration, 8) };
                  }
                  return next;
                });
              }}
            >
              {CLIPS.map((clip) => (
                <option key={clip} value={clip}>
                  {clip}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            Duration
            <input
              type="number"
              min={0.5}
              max={30}
              step={0.5}
              value={scene.animation.duration}
              onChange={(event) =>
                setScene((prev) => ({
                  ...prev,
                  animation: { ...prev.animation, duration: Number(event.target.value) },
                }))
              }
            />
          </label>
          <RoutePlanningPreview />
          <p className="hint">同じ JSON がスタジオと Blender レンダラを駆動します。教会美術は顔料・金地・鉛線・漆喰の画法に合わせています。</p>
        </aside>
      </div>

      <footer className="timeline">
        <button type="button" className="primary" disabled={!assetReady} onClick={() => setPlaying((value) => !value)}>
          {playing ? 'Pause' : 'Play'}
        </button>
        <input
          type="range"
          min={0}
          max={scene.animation.duration}
          step={0.01}
          value={time}
          onChange={(event) => {
            seekTime(Number(event.target.value), scene.animation.duration);
          }}
        />
        <span>
          {time.toFixed(2)}s / {scene.animation.duration.toFixed(2)}s
        </span>
        <button type="button" onClick={addCameraKey}>
          Key camera
        </button>
        <button type="button" onClick={addMorphKey}>
          Key morphs
        </button>
        <button
          type="button"
          onClick={() => {
            setScene(cloneScene(DEFAULT_SCENE));
            seekTime(0, DEFAULT_SCENE.animation.duration);
          }}
        >
          Reset
        </button>
        <span className="status" role="status">{status}</span>
      </footer>
    </div>
  );
}
