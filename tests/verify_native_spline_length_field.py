"""Small actual real-GNM readback cross-check: spline field versus 85 points."""
from pathlib import Path
from dataclasses import replace
import sys,hashlib,json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,hair_rest_comb as hc
from lib.scene import load_scene,validate_scene_dict
from lib.hair_static_density_research import prepare_transition,check_transition
from lib.native_position_refresh_research import make_native_refresh_object,drop_native_refresh_object
from lib.native_spline_lengths_research import read_lengths_and_endpoints,verify_direct_evaluated_length
import native_dense_curve_io as dense
args=sys.argv[sys.argv.index("--")+1:];assert len(args)==1
pack=Path(args[0]);assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);character._ASSET=a
official=pack.parent.parent.parent/"morphstage-official-gnm"/"gnm_body.npz"
t,r=prepare_transition(a,official);new=check_transition(a,t,official);old=t.old_binding
assert r["binding_hash"]=="db87c116de298bc05fbf53c211cd97ac27df579578eefc6028e19b092d43ecda"
s=load_scene(ROOT/"presets"/"athletic_walk.json")
s["render"].update(engine="cycles",format="png_seq",device="CPU")
s["character"].update(hair="short_textured",hair_present=True,hair_density=1.,hair_detail="native_strands",hair_length_m=.035,hair_color="#1e1510",facial_groom_detail="legacy",beard="none")
s=validate_scene_dict(s);e=character.evaluate_character(s,0.)
assert hashlib.sha256(np.ascontiguousarray(e["body"],dtype="<f4").tobytes()).hexdigest()=="f05f8927db0232fcc04fc0c3a440b03abd3ff30bc3bab64c6c974cf233ec2ae0"
wanted=[57703,9988,31444,93830,69030,98985,77067,109289,34614,95029,39213,39763]
rows=np.flatnonzero(np.isin(old.strand_ids,wanted));assert len(rows)==len(wanted)
for tag,b in (("old",old),("new_root_layout",new)):
 b=replace(b,strand_ids=b.strand_ids[rows],root_faces=b.root_faces[rows],barycentric=b.barycentric[rows],radius=b.radius[rows])
 result=hc.build_scalp_rest_comb(a,e["rest"],e["body"],style=e["hair_style"],length_m=.035,binding=b,wind=e["wind_force"])
 obj,g=make_native_refresh_object("Native length field proof "+tag,result.bundle,e["colors"]["hair"])
 try:
  L,p,R=read_lengths_and_endpoints(obj,len(rows));q,r=dense.read_evaluated(obj,len(rows))
  assert np.array_equal(p.view(np.uint32),q[:,[0,-1]].view(np.uint32)) and np.array_equal(R.view(np.uint32),r[:,[0,-1]].view(np.uint32))
  print("SPLINE_LENGTH_PROOF",json.dumps(dict(tag=tag,sample=len(rows),ids=b.strand_ids.tolist(),actual_dense_count=q.shape[1],max_abs_um=verify_direct_evaluated_length(L,q),min_mm=float(L.min()*1000.),max_mm=float(L.max()*1000.))),flush=True)
 finally:drop_native_refresh_object(obj,g)
