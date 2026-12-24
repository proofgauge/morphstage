import { describe,expect,it } from 'vitest';
import { inheritHairFields, resolveHairControls,nativeStrandCount,presetHairLength } from '../src/contract/hairControls';
import { DEFAULT_SCENE, parseScene } from '../src/contract/scene';
describe('hair control semantics',()=>{
  it('separates authored density zero from explicit absence',()=>{
    expect(nativeStrandCount(resolveHairControls({}))).toBe(0);
    expect(nativeStrandCount(resolveHairControls({hair_detail:'native_strands',hair_density:0}))).toBe(54000);
    expect(nativeStrandCount(resolveHairControls({hair_detail:'native_strands',hair_density:.5}))).toBe(60000);
    expect(nativeStrandCount(resolveHairControls({hair_detail:'native_strands'}))).toBe(120000);
    expect(nativeStrandCount(resolveHairControls({hair_detail:'native_strands',hair_present:false}))).toBe(0);
    expect(presetHairLength('short_textured')).toBeCloseTo(.035);
  });
  it('rejects invalid explicit control values',()=>{
    expect(()=>resolveHairControls({hair_density:NaN})).toThrow();
    expect(()=>resolveHairControls({hair_length_m:.1})).toThrow();
    expect(()=>resolveHairControls({hair_detail:'native_strands',hair_length_m:.31})).toThrow();
  });
  it('retains authored member controls and re-inherits future primary edits',()=>{
    const primary={...DEFAULT_SCENE.character,hair_detail:'native_strands' as const,hair_length_m:.10,hair_density:.5,hair_present:true};
    const doc=parseScene({...DEFAULT_SCENE,character:primary,characters:[{id:'inherit'},{id:'legacy',hair_detail:'legacy'},{id:'off',hair_present:false}]});
    const members=doc.characters!;
    expect(members[0].hair_detail).toBeUndefined();
    expect(members[0].hair_length_m).toBeUndefined();
    const get=(primary:typeof doc.character,index:number)=>resolveHairControls(inheritHairFields(primary,members[index]));
    expect(nativeStrandCount(get(doc.character,0))).toBe(60000);
    expect(get(doc.character,1).lengthM).toBeUndefined();
    expect(get(doc.character,2).present).toBe(false);
    const edited={...doc.character,hair_present:false,hair_length_m:.12,hair_density:.8};
    const reparsed=parseScene({...doc,character:edited});
    expect(reparsed.characters![0].hair_length_m).toBeUndefined();
    expect(get(edited,0)).toMatchObject({present:false,lengthM:.12,density:.8});
    expect(get(edited,1)).toMatchObject({detail:'legacy',lengthM:undefined,present:false});
    expect(resolveHairControls(inheritHairFields(edited,{hair_present:true,hair_length_m:.08}))).toMatchObject({present:true,lengthM:.08,density:.8});
  });
  it('enforces authored array count and object shape before building cast',()=>{
    for(const characters of [null,[],Array.from({length:9},()=>({})),{},[null]]){
      expect(()=>parseScene({...DEFAULT_SCENE,characters})).toThrow(/1–8 objects/);
    }
    expect(parseScene({...DEFAULT_SCENE,characters:Array.from({length:8},(_,i)=>({id:String(i)}))}).characters).toHaveLength(8);
  });
});
