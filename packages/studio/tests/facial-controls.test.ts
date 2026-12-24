import {describe,it,expect} from 'vitest';
import {FACIAL_REGIONS,FACIAL_PROFILES,resolveFacialControls,inheritFacialFields,facialRegionActive,validateFacialRender,type FacialControlFields} from '../src/contract/facialControls';
import {DEFAULT_SCENE,parseScene} from '../src/contract/scene';

describe('opt-in facial region scene contract',()=>{
  it('preserves legacy defaults and keeps each independent region absent unless authored',()=>{
    const c=resolveFacialControls({});
    expect(c.detail).toBe('legacy');
    expect(FACIAL_REGIONS.every(r=>!facialRegionActive(c,r))).toBe(true);
    const visible=resolveFacialControls({facial_groom_detail:'native_strands',facial_brows:{present:true,density:0},facial_jaw:{present:true,density:.71,color:'#Aa093F'}});
    expect(facialRegionActive(visible,'brows')).toBe(false);
    expect(facialRegionActive(visible,'jaw')).toBe(true);
    expect(facialRegionActive(visible,'mustache')).toBe(false);
    expect(visible.regions.jaw.color).toBe('#aa093f');
    expect(visible.regions.mustache.length_m).toBe(.012);
  });
  it('enforces each region length range, color, presence, density and unknown fields',()=>{
    for(const r of FACIAL_REGIONS){
      const p=FACIAL_PROFILES[r],key=`facial_${r}`;
      for(const length_m of [p.minimum,p.maximum])expect(()=>resolveFacialControls({[key]:{length_m}} as FacialControlFields)).not.toThrow();
      for(const length_m of [p.minimum-.0001,p.maximum+.0001,NaN,Infinity,null,'1'])expect(()=>resolveFacialControls({[key]:{length_m}} as FacialControlFields)).toThrow();
      for(const bad of [{present:1},{present:null},{density:null},{density:NaN},{density:-.1},{density:1.1},{color:'red'},{color:'#abc'},{color:null},{unknown:true},null,[]])expect(()=>resolveFacialControls({[key]:bad} as FacialControlFields)).toThrow();
    }
    expect(()=>resolveFacialControls({facial_groom_detail:null as never})).toThrow();
  });
  it('replaces whole cast region objects and validates inherited active controls',()=>{
    const primary={facial_groom_detail:'native_strands' as const,facial_jaw:{present:true,color:'#aabbcc',density:.25,length_m:.08},facial_brows:{present:true,color:'#112233'}};
    const cast=resolveFacialControls(inheritFacialFields(primary,{facial_jaw:{present:true,color:'#334455'}}));
    expect(cast.regions.jaw).toEqual({present:true,color:'#334455',density:1,length_m:.016});
    expect(cast.regions.brows.color).toBe('#112233');
    expect(()=>validateFacialRender(cast,{engine:'eevee',format:'mp4'})).toThrow();
    expect(()=>validateFacialRender(cast,{engine:'cycles',format:'glb'})).toThrow();
    expect(()=>validateFacialRender(cast,{engine:'cycles',format:'png_seq'})).not.toThrow();
    expect(()=>validateFacialRender(resolveFacialControls(inheritFacialFields(primary,{facial_groom_detail:'legacy'})),{engine:'eevee',format:'glb'})).not.toThrow();
  });
  it('keeps native fields across Studio JSON input/output without changing legacy beard settings',()=>{
    const input=structuredClone(DEFAULT_SCENE);
    input.character.beard='full';
    input.character.beard_color='#654321';
    input.character.facial_groom_detail='native_strands';
    input.character.facial_brows={present:true,color:'#345678',density:.6,length_m:.009};
    input.character.facial_jaw={present:true,color:'#123456',density:.9,length_m:.03};
    input.character.facial_mustache={present:false,color:'#abcdef'};
    input.characters=[{...input.character,facial_jaw:{present:false}},{...DEFAULT_SCENE.character}];
    const round=parseScene(JSON.parse(JSON.stringify(parseScene(input))));
    expect(round.character.facial_brows).toEqual(input.character.facial_brows);
    expect(round.character.facial_jaw).toEqual(input.character.facial_jaw);
    expect(round.character.facial_mustache).toEqual(input.character.facial_mustache);
    expect(round.character.beard).toBe('full');
    expect(round.character.beard_color).toBe('#654321');
    expect(round.characters?.[0].facial_jaw).toEqual({present:false});
    expect(round.characters?.[0].facial_brows).toEqual(input.character.facial_brows);
    expect(round.characters?.[1].facial_brows).toBeUndefined();
    expect(resolveFacialControls(inheritFacialFields(round.character,round.characters![1])).regions.brows.color).toBe('#345678');
    const legacy=parseScene(structuredClone(DEFAULT_SCENE));
    expect(legacy.character.facial_groom_detail).toBeUndefined();
    expect(legacy.character.facial_brows).toBeUndefined();
  });
});
