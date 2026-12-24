/* Fixed chiton identity reference, actual local Studio source.
 * Opt-in diagnostic using the existing Node/TypeScript install.
 * No network; only four authorized pack files served via fetch mock.
 */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../packages/studio');
const fromStudio=require('node:module').createRequire(path.join(root,'package.json'));
const ts=fromStudio('typescript');
require.extensions['.ts']=(mod,file)=>{
  assert.ok(file.startsWith(path.join(root,'src')+path.sep));
  const source=fs.readFileSync(file,'utf8');
  const {outputText}=ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.CommonJS,esModuleInterop:true,resolveJsonModule:true}});
  mod._compile(outputText,file);
};
globalThis.fetch=async url=>{
  assert.match(url,/^\/gnm\/(body\.json|body\.bin|parts\.bin|rig\.json)$/);
  const buf=fs.readFileSync(path.join(root,'../../assets',url.slice(1)));
  return new Response(buf,{status:200,headers:{'content-type':url.endsWith('json')?'application/json':'application/octet-stream'}});
};
const gnm=fromStudio('./src/gnm/load.ts');
const lbs=fromStudio('./src/gnm/lbs.ts');
const motion=fromStudio('./src/motion/engine.ts');
const life=fromStudio('./src/motion/life.ts');
const wardrobe=fromStudio('./src/wardrobe/build.ts');
const coll=fromStudio('./src/wardrobe/collide.ts');
const ori=fromStudio('./src/motion/orient.ts');
const plant=fromStudio('./src/motion/plant.ts');
const fx=fromStudio('./src/weather/fx.ts');
const crypto=require('node:crypto');
const same=(a,b)=>a===undefined||b===undefined?a===b:a.constructor===b.constructor&&a.length===b.length&&Buffer.from(a.buffer,a.byteOffset,a.byteLength).equals(Buffer.from(b.buffer,b.byteOffset,b.byteLength));
const fields=['positions','indices','skinIndex','skinWeight','sources'];
const diffs=(a,b)=>fields.filter(k=>!same(a[k],b[k]));
const by=(L,name)=>L.find(l=>l.name===name);
const hash=a=>crypto.createHash('sha256').update(Buffer.from(a.buffer,a.byteOffset,a.byteLength)).digest('hex');
function context(asset,morph,t) {
 let pose=motion.evaluateAnimation('walk_cycle',t);
 pose=life.applyLife(pose,t,undefined);
 pose=motion.applyRom(motion.applyAnatomy(pose),asset.rig.rom);
 const rest=gnm.applyMorphs(asset,morph,motion.correctiveWeights(pose));
 const identity=gnm.applyMorphs(asset,morph,{});
 const bind=gnm.applyJointMorphs(asset,morph),names=asset.manifest.jointNames;
 const fk=lbs.forwardKinematics(bind,asset.jointParent,motion.poseToLocal(pose,names),pose.root);
 const h=names.indexOf('hips');
 const pivot=[fk.joints[3*h],fk.joints[3*h+1],fk.joints[3*h+2]];
 const orient=q=>ori.orientPoints(q,pivot,pose.orient);
 let body=orient(lbs.linearBlendSkin(rest,bind,asset.skinIndex,asset.skinWeight,fk.joints,fk.rotations));
 let ymin=Infinity;for(let k=1;k<body.length;k+=3)ymin=Math.min(ymin,body[k]);
 const dy=ori.shouldPlant(pose.support,ymin)?ori.plantOffset(body):0;
 body=ori.shiftY(body,dy);
 const shift=plant.plantLocomotion(body,pose.support,t,'fixed-chiton-qa',asset.positions);
 body=plant.shiftXYZ(body,shift);
 const world=q=>plant.shiftXYZ(ori.shiftY(orient(q),dy),shift);
 const normals=ori.orientPoints(lbs.skinNormals(asset.normals,asset.skinIndex,asset.skinWeight,fk.rotations),[0,0,0],pose.orient);
 const joints=world(fk.joints);
 return {rest,identity,bind,fk,body,normals,joints,names,world};
}
function poseLayers(asset,ctx,layers,t,force,wind) {
 let pushed=[];
 for(const l of layers) {
  const skinned=wardrobe.skinLayer(l,asset,ctx.fk.joints,ctx.fk.rotations,ctx.bind);
  const rigid=l.name.startsWith('sandal')||l.name.startsWith('boot')||l.name.startsWith('armband')||l.name.startsWith('bracelet')||['belt','circlet','headband','usekh','necklace'].includes(l.name)||l.name.startsWith('glasses');
  const posed=fx.applyWindGarment(skinned,force,t,wind.turbulence,rigid ? 0.05 : 1);
  pushed.push({layer:l,skinned,posed});
 }
 return coll.coupleShellWind(pushed).map(x=>({layer:x.layer,posed:ctx.world(x.posed)}));
}
async function main() {
 const a=await gnm.loadGnmAsset();assert.equal(a.manifest.sourceWeightsSha256,'262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353');assert.ok(a.jointMorphs);
 const morph=JSON.parse(fs.readFileSync(path.join(root,'../../presets/athletic_walk.json'),'utf8')).character.morphs;
 const w=wardrobe.resolveWardrobe('greek_chiton','#1f7a4d',{modesty_mode:'youtube_safe'});
 const identity=gnm.applyMorphs(a,morph,{}),bind=gnm.applyJointMorphs(a,morph);
 const neutral=wardrobe.buildWardrobe(a,identity,w,bind),neutralFixed=wardrobe.buildWardrobe(a,identity,w,bind,identity);
 for(let k=0;k<neutral.length;k++){assert.equal(neutral[k].name,neutralFixed[k].name);assert.deepEqual(diffs(neutral[k],neutralFixed[k]),[])}
 const ref=by(neutral,'chiton_lower');
 console.log(JSON.stringify({neutral_reference_all_layers_exact:true,vertices:ref.positions.length/3,material_sha:hash(ref.positions)}));
 for(const frame of [0,2,13,20]) {
  const t=frame/24,ctx=context(a,morph,t);
  const old=wardrobe.buildWardrobe(a,ctx.rest,w,ctx.bind);
  const current=wardrobe.buildWardrobe(a,ctx.rest,w,ctx.bind,ctx.identity);
  assert.deepEqual(diffs(by(current,'chiton_lower'),ref),[]);
  const sourceChanges={};
  for(let k=0;k<old.length;k++) {
   assert.equal(old[k].name,current[k].name);
   if(old[k].name!=='chiton_lower') {let d=diffs(old[k],current[k]);if(d.length)sourceChanges[old[k].name]=d;}
  }
  assert.deepEqual(sourceChanges,{});
  for(const wind0 of frame===2?[{strength:0,gust:0,turbulence:0},{strength:.8,gust:.35,turbulence:.25}]:[{strength:0,gust:0,turbulence:0}]) {
   const wind=fx.resolveWind({...wind0,direction_deg:40}),force=fx.windForce(wind,t,[0,0,0]);
   const A=poseLayers(a,ctx,old,t,force,wind),B=poseLayers(a,ctx,current,t,force,wind);
   const nonTargetPre=A.filter(x=>x.layer.name!=='chiton_lower').filter((x,i)=>!same(x.posed,B.find(y=>y.layer.name===x.layer.name).posed)).map(x=>x.layer.name);
   assert.deepEqual(nonTargetPre,[]);
   const C=coll.resolveGarmentCollisions(ctx.body,ctx.normals,a.masks.skin,A,ctx.joints,ctx.names);
   const D=coll.resolveGarmentCollisions(ctx.body,ctx.normals,a.masks.skin,B,ctx.joints,ctx.names);
   const nonTargetAfter=C.filter(x=>x.layer.name!=='chiton_lower').filter(x=>!same(x.posed,D.find(y=>y.layer.name===x.layer.name).posed)).map(x=>x.layer.name);
   console.log(JSON.stringify({frame,wind:wind0,material_exact:true,nonTargetSourceChanged:sourceChanges,nonTargetPreChanged:nonTargetPre,nonTargetResolvedChanged:nonTargetAfter,old_material_sha:hash(by(old,'chiton_lower').positions),fixed_material_sha:hash(by(current,'chiton_lower').positions),resolved_lower_equal:same(C.find(x=>x.layer.name==='chiton_lower').posed,D.find(x=>x.layer.name==='chiton_lower').posed)}));
  }
 }
 // Identity and hem length controls are not frozen by the time invariant
 // reference. Reapplying a different explicit setting still builds its
 // own anchored source (the user's geometry is never edited in place).
 const alt={...morph,height:.92,weight:.75},altId=gnm.applyMorphs(a,alt,{}),altBind=gnm.applyJointMorphs(a,alt);
 assert.ok(!same(by(wardrobe.buildWardrobe(a,altId,w,altBind,altId),'chiton_lower').positions,ref.positions));
 const shorter={...w,hem_length:.5};
 assert.ok(!same(by(wardrobe.buildWardrobe(a,identity,shorter,bind,identity),'chiton_lower').positions,ref.positions));
 console.log(JSON.stringify({different_identity_changes_material:true,existing_hem_control_changes_material:true}));
}
main().catch(e=>{console.error(e);process.exitCode=1});
