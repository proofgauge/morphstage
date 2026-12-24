"""One bounded actual native Cloth reference on two separate original rectangular material panels, same GNM crop.
CPU only, no material rest relabel, no raw data export or new dependency.
"""
from pathlib import Path
import runpy,hashlib
a=Path(__file__).with_name("diagnose_planar_chiton_distributed_folds.py")
s=a.read_bytes()
assert hashlib.sha1(("blob %d"%len(s)).encode()+bytes(1)+s).hexdigest()=="274ba7aaaa906980b9e70df00b6ebcf1b8948355"
g=runpy.run_path(str(a))

# Reuse the exact previously approved distributed material coordinates,
# pose and source coverage eligibility. Duplicate ONLY the two side seam
# boundaries, retaining the identical triangular material area, with
# virtual sewing edges between actual corresponding material vertices.
assert g["candidate"]["all_initial_gates_pass"] and g["candidate"]["all_normal_source_n_retained"]==8295
for name in ("bpy","np","json","time","math","hashlib","os","stat","Path","collide","BVHTree","Vector","source_group","skin_vertices","skin_faces","body_tree","colliders","surface","sign","covered_body","spine","source_labels","ray_cover","init_ray","static_views","init_views","cloth_view","VIEWS","W","H","region_counts","quant","p_new","Fnew","ncol","nrow","u","v","W_mat","H_mat","previous_widths","fixed_indices","mass_new","rest_area","render_path"):
 globals()[name]=g[name]
assert bpy.app.version==(4,3,2) and not bpy.app.online_access
split=int(fixed_indices[20])
assert 0<split<ncol and abs(float(u[split])-previous_widths[0])<1e-12
canon=[];uv2=[];panel_ids=[];faces=[];pins=[];hem=[];rest3=[];pose3=[]
for k,(cols,start,width) in enumerate(((np.arange(0,split+1),0.,previous_widths[0]),(np.arange(split,ncol+1),previous_widths[0],previous_widths[1]))):
 nc=len(cols);offset=len(canon)
 for i in range(nrow):
  for j,c in enumerate(cols):
   original=i*ncol+int(c%ncol);id0=len(canon)
   uu=float(u[int(c%ncol)]) if c<ncol else W_mat
   local_u=uu-start
   canon.append(original);uv2.append([local_u,float(v[i])]);panel_ids.append(k)
   # Two independent true flat rectangles. Seam virtual spring edges
   # are not actual fabric edges and are NOT used in material metric.
   rest3.append([local_u-width*.5,float(v[0]-v[i]),float(k)*.20])
   pose3.append(p_new[original])
   if i==0 and int(c%ncol) in fixed_indices:pins.append(id0)
   if i==nrow-1:hem.append(id0)
 for i in range(nrow-1):
  for j in range(nc-1):
   a=offset+i*nc+j;b=a+1;c=a+nc;d=b+nc
   faces.extend([(a,b,c),(b,d,c)])
canonical=np.asarray(canon,np.int32);uv2=np.asarray(uv2,np.float64);native_rest=np.asarray(rest3,np.float64);initial_native=np.asarray(pose3,np.float32)
native_F=np.asarray(faces,np.int32);pins=np.asarray(pins,np.int32);hem=np.asarray(hem,np.int32)
seams=[]
for original in np.unique(canonical):
 ids=np.flatnonzero(canonical==original)
 if len(ids)==2:seams.append(ids.tolist())
 else:assert len(ids)==1
seams=np.asarray(seams,np.int32)
assert len(seams)==2*nrow and len(initial_native)==960+2*nrow and len(native_F)==1728
assert len(pins)==42 and len(np.unique(canonical[pins]))==40
np.testing.assert_array_equal(initial_native[seams[:,0]],initial_native[seams[:,1]])
# Canonical face topology is the same genuine distributed material
# placement, merely cut along its two side seams. Verify with sorted
# triangle IDs, no duplicated actual faces or old lower-shell geometry.
np.testing.assert_array_equal(np.asarray(sorted(map(tuple,np.sort(canonical[native_F],axis=1)))),np.asarray(sorted(map(tuple,np.sort(Fnew,axis=1)))))
E=np.unique(np.sort(np.concatenate([native_F[:,[0,1]],native_F[:,[1,2]],native_F[:,[2,0]]]),axis=1),axis=0)
assert not any(tuple(q) in set(map(tuple,E)) for q in seams)
assert np.all(np.asarray(panel_ids)[native_F]==np.asarray(panel_ids)[native_F[:,0,None]])
rest_len=np.linalg.norm(native_rest[E[:,0]]-native_rest[E[:,1]],axis=1)
def area3(p):
 q=p[native_F].astype(np.float64)
 return .5*np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)
rest_area_native=area3(native_rest)
assert np.min(rest_len)>0 and np.min(rest_area_native)>0
total_area=float(rest_area_native.sum());np.testing.assert_allclose(total_area,float(rest_area.sum()),rtol=0,atol=1e-12)
mass_total=.18*total_area;np.testing.assert_allclose(mass_total,float(mass_new.sum()),rtol=0,atol=1e-12)
vertex_area=np.zeros(len(initial_native));np.add.at(vertex_area,native_F.ravel(),np.repeat(rest_area_native/3.,3))
mass_lumped=mass_total/len(initial_native)
# Native Cloth has a per-vertex scalar mass, not distributed area weights.
# This is an independent compiled model, not falsely an equivalent
# area-mass solver. Exact material dimensions and total mass unchanged.
print("MORPHSTAGE_NATIVE_SEWN_MATERIAL",json.dumps({"native_vertices":len(initial_native),"native_faces":len(native_F),"native_true_edges":len(E),"loose_sewing_pairs":len(seams),"physical_cut_supports":len(np.unique(canonical[pins])),"native_pinned_vertices":len(pins),"same_panel_widths_m":previous_widths.tolist(),"same_panel_height_m":H_mat,"true_material_area_m2":total_area,"total_mass_kg":mass_total,"uniform_vertex_mass_kg":mass_lumped,"native_uniform_vs_true_tributary_mass_ratio":quant(mass_lumped/(.18*vertex_area)),"rest_edge_mm":quant(rest_len*1000),"initial_seams_gap_mm":float(np.linalg.norm(initial_native[seams[:,0]]-initial_native[seams[:,1]],axis=1).max()*1000),"geometry_native_rest_2d":True,"old_skin_shell_not_rest":True,"uniform_mass_not_area_mass_equal":True}),flush=True)
# Canonical seam equivalence is used ONLY for topology adjacency in
# triangle overlap counting. Actual evaluated duplicate vertices and
# triangles remain for body, source rays, seam gap and ALL measurements.
def true_overlaps(p):
 tree=BVHTree.FromPolygons(p.tolist(),native_F.tolist(),all_triangles=True,epsilon=0.)
 raw=0;physical=0
 for i,j in tree.overlap(tree):
  if i>=j:continue
  if not np.any(native_F[i,:,None]==native_F[j,None,:]):raw+=1
  if not np.any(canonical[native_F[i],None]==canonical[native_F[j]][None,:]):physical+=1
 return tree,physical,raw,len(tree.overlap(body_tree)),{name:len(tree.overlap(tr)) for name,tr,_,_ in colliders}
def measure(p):
 p=p.astype(np.float32)
 ratio=np.linalg.norm(p[E[:,0]].astype(np.float64)-p[E[:,1]].astype(np.float64),axis=1)/rest_len
 ar=area3(p)/rest_area_native
 pin=float(np.linalg.norm(p[pins]-initial_native[pins],axis=1).max()*1000)
 seam=float(np.linalg.norm(p[seams[:,0]]-p[seams[:,1]],axis=1).max()*1000)
 sample=[p,p[E].mean(1),p[native_F].mean(1)]
 old_body=[collide.penetration_stats(q,surface,c) for q,c in zip(sample,[.001,0.,0.],strict=True)]
 tree,self0,raw_self,body0,other0=true_overlaps(p)
 # Actual true body and other-garment clearances at every authored frame,
 # not just penetration, using the same 8/6 mm gates as prior diagnostics.
 bad=[];min_gap=[]
 for q in sample:
  gaps=[]
  for z in q:
   hit,no,face,dist=body_tree.find_nearest(tuple(z));assert face is not None
   orient=float((z-np.asarray(hit))@(np.asarray(no)*sign[face]))
   gaps.append(float(dist) if orient>=0 else -float(dist))
  gaps=np.asarray(gaps);bad.append(int((gaps<collide.BODY_CLEARANCE-1e-7).sum()));min_gap.append(float(gaps.min()*1000))
 other_bad={}
 for name,other,bbmin,bbmax in colliders:
  count=0
  for q in sample:
   inside=np.all((q>=bbmin-.006)&(q<=bbmax+.006),axis=1)
   for z in q[inside]:
    hit,no,face,dist=other.find_nearest(tuple(z),.006)
    count+=int(face is not None)
  other_bad[name]=count
 gates={"material_edge":not np.any((ratio<.92)|(ratio>1.08)),"face_area":not np.any((ar<.92)|(ar>1.08)),"total_area":abs(float(area3(p).sum()/total_area)-1.)<=.001,"pin":pin<=1e-6,"sewing_gap_le_1mm":seam<=1.,"body_and_all_triangle_contact":not any(q[0] for q in old_body) and not (self0 or body0 or any(other0.values())),"actual_body_other_margin":not any(bad) and not any(other_bad.values()),"hem_above_floor":float(p[hem,1].min())>=0.}
 q={"edge_min":float(ratio.min()),"edge_max":float(ratio.max()),"compressed":int((ratio<.92).sum()),"extended":int((ratio>1.08).sum()),"face_area_min":float(ar.min()),"face_area_max":float(ar.max()),"face_area_outside":int(((ar<.92)|(ar>1.08)).sum()),"total_area_ratio":float(area3(p).sum()/total_area),"native_pin_error_mm":pin,"max_actual_seam_gap_mm":seam,"old_body_v_e_f":old_body,"actual_signed_body_min_mm":min_gap,"actual_body_margin_counts_v_e_f":bad,"other_layer_sample_margin_counts":other_bad,"actual_body_triangles":body0,"actual_other_layer_triangles":other0,"actual_self_overlap_nonadjacent_after_logical_seam_adjacency":self0,"native_distinct_id_raw_self_overlap":raw_self,"min_hem_y":float(p[hem,1].min()),"all_frame_gates":all(gates.values()),"gates":gates}
 return q,tree
def full_report(p,tree,base):
 winner,signed,_=collide._covering_contacts(covered_body,p,native_F.reshape(-1),spine,surface=surface)
 flags=(winner>=0)&(signed>.0005)
 normal,_=ray_cover(tree,"normal");radial,_=ray_cover(tree,"source_radial")
 prior=init_ray["normal"][0]==1;radial_prior=init_ray["source_radial"][0]==1
 nret=int((prior&(normal==1)).sum());nr=nret/int(prior.sum())
 views={}
 for yaw in VIEWS:
  old=init_views[yaw];new=cloth_view(tree,static_views[yaw]);keep=old&new
  views[str(yaw)]={"prior":int(old.sum()),"retained":int(keep.sum()),"newly_visible":int((old&~new).sum()),"retention":float(keep.sum()/old.sum())}
 gates={**base["gates"],"old_proxy_zero":int(flags.sum())==0,"old_proxy_retention":float((winner>=0).mean())>=.95,"true_normal_source_retention":nr>=.95,"all_five_views":all(v["retention"]>=.95 for v in views.values())}
 return {**base,"old_proxy_pokes":int(flags.sum()),"old_proxy_retention":float((winner>=0).mean()),"old_proxy_flag_regions":region_counts(source_labels[flags]),"true_normal_prior_count":int(prior.sum()),"true_normal_retained":nret,"true_normal_retention":nr,"true_radial_retention":float((radial_prior&(radial==1)).sum()/radial_prior.sum()),"views":views,"all_full_gates_pass":all(gates.values()),"gates":gates}
def yup(v):return np.column_stack([v[:,0],-v[:,2],v[:,1]]).astype(np.float32)
def back(v):return np.column_stack([v[:,0],v[:,2],-v[:,1]]).astype(np.float32)
def native_obj(name,v,f,edges=None):
 mesh=bpy.data.meshes.new(name+"Mesh")
 mesh.from_pydata(yup(v).tolist(),[] if edges is None else edges.tolist(),np.asarray(f).reshape(-1,3).tolist())
 mesh.update()
 o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);return o
def collider(name,v,f):
 o=native_obj(name,v,f);o.modifiers.new("ActualCollision","COLLISION")
 o.collision.thickness_outer=.002;o.collision.thickness_inner=.002;o.collision.cloth_friction=5.
 return o
FRAMES=25
ARM_BUDGET=180.
def setup(wind_on):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 assert not bpy.app.online_access
 scene=bpy.context.scene;scene.render.fps=24;scene.render.fps_base=1.;scene.frame_start=1;scene.frame_end=FRAMES;scene.gravity=(0.,0.,-9.81)
 collider("ActualOfficialSkin",skin_vertices,skin_faces)
 for x in source_group:collider("Actual_"+x["name"],x["posed"],x["indices"])
 o=native_obj("TwoPlanarPanelsSewnCrop",initial_native,native_F,seams)
 # Loose seam springs in Blender's native Cloth API. The original
 # physical panel faces never bridge these duplicate boundaries.
 actual_edges=np.asarray([tuple(e.vertices) for e in o.data.edges],np.int32)
 actual_edge_set=set(map(tuple,np.sort(actual_edges,axis=1)));seam_set=set(map(tuple,np.sort(seams,axis=1)))
 assert seam_set<=actual_edge_set and len(actual_edge_set)==len(E)+len(seams)
 basis=o.shape_key_add(name="PlacedPanelBasis")
 rest_key=o.shape_key_add(name="ActualSeparateRectangleMaterialRest")
 rest_key.data.foreach_set("co",yup(native_rest).ravel());rest_key.value=0.
 vg=o.vertex_groups.new(name="ExactCropSupportCorrespondence");vg.add(pins.tolist(),1.,"REPLACE")
 modifier=o.modifiers.new("NativeCPUSewnCloth","CLOTH");sm=modifier.settings
 # Same fixed native reference recipe from q16/c4 previous experiments.
 # Native Blender settings/field units do not claim exact K500 N/m or
 # custom 2 m/s pressure mapping. True material lengths and all acceptance
 # thresholds below remain independent.
 sm.quality=16;sm.mass=mass_lumped
 sm.tension_stiffness=15.;sm.compression_stiffness=15.;sm.shear_stiffness=15.;sm.bending_stiffness=.5
 sm.tension_damping=5.;sm.compression_damping=5.;sm.shear_damping=5.;sm.air_damping=1.
 sm.vertex_group_mass=vg.name;sm.pin_stiffness=1.;sm.use_dynamic_mesh=False;sm.rest_shape_key=rest_key
 sm.use_sewing_springs=True
 assert sm.rest_shape_key==rest_key and not sm.use_dynamic_mesh and sm.use_sewing_springs
 cs=modifier.collision_settings;cs.use_collision=True;cs.distance_min=.006;cs.use_self_collision=True;cs.self_distance_min=.004;cs.collision_quality=4;cs.self_friction=5.
 modifier.point_cache.frame_start=1;modifier.point_cache.frame_end=FRAMES;modifier.point_cache.use_disk_cache=False
 assert not modifier.point_cache.use_disk_cache and sm.quality==16 and cs.collision_quality==4
 bpy.ops.object.effector_add(type="WIND",location=(0.,0.,.50));field=bpy.context.object
 angle=math.radians(40);direction=Vector((math.sin(angle),-math.cos(angle),0.))
 field.rotation_mode="QUATERNION";field.rotation_quaternion=direction.to_track_quat("Z","Y")
 field.field.strength=0.;field.field.flow=0.
 for frame,strength in [(1,0.),(7,0.),(13,5.),(19,5.),(25,0.)]:
  field.field.strength=strength if wind_on else 0.;field.field.keyframe_insert(data_path="strength",frame=frame)
 action=field.animation_data.action if field.animation_data else None
 if action:
  for fc in action.fcurves:
   for key in fc.keyframe_points:key.interpolation="LINEAR"
 print("MORPHSTAGE_NATIVE_SEWN_SETTINGS",json.dumps({"wind":wind_on,"fps":24,"steps_per_frame":sm.quality,"collision_iterations":cs.collision_quality,"per_vertex_mass_kg":sm.mass,"sewing":bool(sm.use_sewing_springs),"sewing_force_max":sm.sewing_force_max,"rest_shape_key":sm.rest_shape_key.name,"dynamic_mesh":bool(sm.use_dynamic_mesh),"bending_model":sm.bending_model,"native_field_strengths":[0.,0.,5.,5.,0.],"native_wind_not_calibrated_mps":True}),flush=True)
 return scene,o,modifier,field
def native_run(wind_on):
 started=time.perf_counter();scene,o,m,field=setup(wind_on)
 out=[];records=[];strengths=[];passed=True;reason=None
 for frame in range(1,FRAMES+1):
  if time.perf_counter()-started>ARM_BUDGET:
   passed=False;reason="180s authored arm budget exceeded";break
  scene.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get();ob=o.evaluated_get(dg);mesh=ob.to_mesh()
  try:
   assert len(mesh.vertices)==len(initial_native)
   v=np.empty(len(initial_native)*3,np.float32);mesh.vertices.foreach_get("co",v);p=back(v.reshape(-1,3))
  finally:ob.to_mesh_clear()
  assert np.isfinite(p).all()
  out.append(p);strengths.append(float(field.field.strength))
  result,tree=measure(p)
  if frame==1 and not np.array_equal(p,initial_native):
   result["all_frame_gates"]=False;result["gates"]["exact_initial_fixed_placement"]=False
  record={"wind":wind_on,"frame":frame,"time_s":(frame-1)/24,"native_field_strength":strengths[-1],"elapsed_s":time.perf_counter()-started,**result}
  if frame in (1,7,13,19,25) or not result["all_frame_gates"]:
   record=full_report(p,tree,record)
   good=record["all_full_gates_pass"]
  else:good=result["all_frame_gates"]
  records.append(record)
  print("MORPHSTAGE_NATIVE_SEWN_FRAME",json.dumps(record,allow_nan=False,separators=(",",":")),flush=True)
  if not good:
   passed=False;reason="first authored material/seam/contact/coverage gate failure";break
 expected=[float(np.interp(t,[1,7,13,19,25],[0.,0.,5.,5.,0.])) if wind_on else 0. for t in range(1,len(strengths)+1)]
 np.testing.assert_allclose(strengths,expected,rtol=0,atol=1e-6)
 return out,records,{"wind":wind_on,"complete":len(out)==FRAMES and passed,"all_observed_frames_pass":passed,"reason":reason,"observed_authored_frames":len(out),"elapsed_s":time.perf_counter()-started,"native_internal_substeps_unobserved":True}
# One fixed reference setting, zero prerequisite and pulse only if zero
# passes all actual authored material/contact/full source-view checks.
z,zr,zs=native_run(False)
print("MORPHSTAGE_NATIVE_SEWN_ARM",json.dumps(zs,allow_nan=False),flush=True)
final={"zero":zs,"pulse":None,"both_authored_arms_pass":False,"full_garment_or_gait_claim":False}
if zs["complete"]:
 p,pr,ps=native_run(True)
 print("MORPHSTAGE_NATIVE_SEWN_ARM",json.dumps(ps,allow_nan=False),flush=True)
 final["pulse"]=ps
 if ps["complete"]:
  zz=np.stack(z);pp=np.stack(p);delta=pp-zz;direction=np.array([math.sin(math.radians(40)),0.,math.cos(math.radians(40))])
  prefix=float(np.linalg.norm(delta[:7],axis=2).max()*1000)
  signed=float(np.mean(delta[18,hem]@direction)*1000)
  residual=float(np.sqrt(np.mean(np.sum(delta[-1,hem]**2,axis=1)))*1000)
  final["causal"]={"pulse_prefix_exact_max_mm":prefix,"hold_hem_signed_direction_mm":signed,"stop_residual_rms_mm":residual,"same_native_field_units_not_physical_mps":True}
  final["both_authored_arms_pass"]=prefix==0. and signed>0. and residual>0.
else:
 final["pulse_not_run_reason"]="zero control failed strict prerequisite"
print("MORPHSTAGE_NATIVE_SEWN_FINAL",json.dumps(final,allow_nan=False),flush=True)
# Optional limited actual shape projection, no geometry transfer. Raster
# hash only if read-only no authorized output directory.
from test_gnm_visual_diagnostic import _project,_png
if len(z):
 bases=[(1,skin_vertices,skin_faces,(191,180,160))]
 for item in source_group:bases.append((2,item["posed"],item["indices"],(111,143,171)))
 pics=[]
 for pp0 in z[:1]+z[-1:]:
  pics.append(np.concatenate([_project(bases+[(2,pp0,native_F,(103,174,137))],yaw) for yaw in (0,90,-35)],axis=1))
 if final["pulse"] is not None and len(p):
  pics.append(np.concatenate([_project(bases+[(2,p[-1],native_F,(103,174,137))],yaw) for yaw in (0,90,-35)],axis=1))
 montage=np.concatenate(pics,axis=0);png=_png(montage)
 print("MORPHSTAGE_NATIVE_SEWN_RASTER",json.dumps({"shape":list(montage.shape),"sha256":hashlib.sha256(png).hexdigest(),"debug_cloth_only_no_full_garment_claim":True}),flush=True)
 if render_path is not None:
  target=render_path.parent/"native-sewn-rectangle-reference.png"
  if target.exists() or target.is_symlink():raise FileExistsError(target)
  fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,"wb") as output:output.write(png)
