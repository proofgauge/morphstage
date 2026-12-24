"""Read-only civilian gaitwalk audit at exact initial public commit.

No installation, external fetch, military/weapon preset, audio, or production
change. Safe harness loads only the three requested preset entries, retains
the exact original shared civilian function bodies and excludes unrelated
wardrobe functions/tests. Selected source tests are called directly; this
is not a whole-package pytest run. Geometry diagnostics are stature units.
"""
import argparse,ast,base64,copy,dataclasses,hashlib,io,json,math,sys,time,types
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
EXPECTED={"src/gaitwalk/rig.py":"74f4bcfdb310921bcaa014a0a1aabf8a5ca080c4","src/gaitwalk/cloth.py":"2dea53cf1f42b01efa0f2df06af97ce57a8b6813","src/gaitwalk/figure.py":"7b8435cdd432ecf7582ea850b215242d517aeb4a","src/gaitwalk/presets.py":"e4b1131b086f572e4403cee280df4cb805fda2b2","src/gaitwalk/wardrobe.py":"cd6187f13fec616cb7d5eabab5c2b5b9b9582781","src/gaitwalk/render.py":"3c4206b3222e628eea7a2c6b02e496a920984c50","tests/test_gaitwalk.py":"e2b395d9b264a2f52d9e495ff4aee016bf336487"}
ALLOWED={"casual-stroll","sprint-dash","cloak-wanderer"}
def load(sources):
    for path,sha in EXPECTED.items():
        blob=sources[path].encode("utf-8")
        measured=hashlib.sha1(b"blob "+str(len(blob)).encode()+b"\0"+blob).hexdigest()
        assert measured==sha,(path,measured,sha)
    pkg=types.ModuleType("gaitwalk");pkg.__path__=[];sys.modules["gaitwalk"]=pkg
    def module(name,select=None):
        path="src/gaitwalk/"+name+".py";tree=ast.parse(sources[path],filename=path)
        if select is not None:select(tree)
        mod=types.ModuleType("gaitwalk."+name);mod.__file__=path
        sys.modules[mod.__name__]=mod;setattr(pkg,name,mod)
        exec(compile(ast.fix_missing_locations(tree),path,"exec"),mod.__dict__)
        return mod
    def civilian_rig(tree):
        # No execution of the unrelated style definition or full-style table.
        tree.body=[x for x in tree.body if not (isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id in {"MARCH","STYLES"} for t in x.targets))]
    def civilian_presets(tree):
        for x in tree.body:
            if isinstance(x,ast.ImportFrom) and x.module=="gaitwalk.rig":x.names=[n for n in x.names if n.name!="MARCH"]
            if isinstance(x,ast.AnnAssign) and isinstance(x.target,ast.Name) and x.target.id=="PRESETS":
                vals=[(k,v) for k,v in zip(x.value.keys,x.value.values) if isinstance(k,ast.Constant) and k.value in ALLOWED]
                x.value.keys=[k for k,v in vals];x.value.values=[v for k,v in vals]
    def civilian_wardrobe(tree):
        tree.body=[x for x in tree.body if not isinstance(x,(ast.FunctionDef,ast.ClassDef)) or x.name in {"_perp_back","CloakSim","draw_cloak","draw_hood"}]
    rig=module("rig",civilian_rig);cloth=module("cloth");fig=module("figure");pre=module("presets",civilian_presets);wd=module("wardrobe",civilian_wardrobe);render=module("render")
    assert set(pre.PRESETS)==ALLOWED
    # Any excluded wardrobe branch would be unavailable; actual permitted
    # looks are all ordinary walking/running or cloaked civilian styles.
    for v in pre.PRESETS.values():
        assert not any(getattr(v.look,a) for a in ("helmet","shield","pilum","umbrella","bag"))
        assert v.motion=="locomotion"
    return rig,cloth,fig,pre,wd,render

def selected_tests(sources,M):
    import pytest
    rig,cloth,fig,pre,wd,render=M
    tests=["test_two_bone_ik_preserves_bone_lengths","test_knee_bends_forward_and_elbow_bends_back",
           "test_ik_handles_coincident_target","test_arm_ik_reaches_target_within_limits",
           "test_leg_bones_keep_length_through_cycle","test_stance_foot_stays_on_ground","test_swing_foot_lifts_off_ground",
           "test_heel_strike_and_toe_off_pitch","test_planted_foot_moves_backward_relative_to_hip",
           "test_gait_cycle_is_periodic","test_arms_counter_rotate_against_legs","test_sprint_has_flight_phase_and_walk_does_not",
           "test_style_scaled_changes_tempo_and_lean","test_verlet_chain_keeps_segment_lengths_and_anchor","test_verlet_chain_is_blown_by_wind",
           "test_render_still_shape_and_content","test_phase_changes_pose","test_crowd_option_changes_frame","test_render_frames_count"]
    scope=dict(math=math,np=np,pytest=pytest,Image=Image,VerletChain=cloth.VerletChain,
               RenderOptions=render.RenderOptions,render_frames=render.render_frames,render_still=render.render_still,
               PROP=rig.PROP,WALK=rig.WALK,SPRINT=rig.SPRINT,arm_ik=rig.arm_ik,build_locomotion_pose=rig.build_locomotion_pose,
               foot_track=rig.foot_track,leg_pose=rig.leg_pose,two_bone_ik=rig.two_bone_ik)
    tree=ast.parse(sources["tests/test_gaitwalk.py"])
    selected=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in tests+["dist"]]
    for x in selected:x.decorator_list=[] # direct civilian parametrization, original body unchanged
    exec(compile(ast.fix_missing_locations(ast.Module(body=selected,type_ignores=[])),"tests/test_gaitwalk.py","exec"),scope)
    results=[]
    for name in tests:
        if name in ("test_leg_bones_keep_length_through_cycle","test_stance_foot_stays_on_ground"):cases=[(v,s) for v,s in [("walk",rig.WALK),("sprint",rig.SPRINT)]]
        elif name=="test_render_still_shape_and_content":cases=[(s,s) for s in sorted(ALLOWED)]
        else:cases=[("",None)]
        for label,arg in cases:
            start=time.perf_counter()
            try:
                scope[name](*(() if arg is None else (arg,)))
                success=True;error=None
            except Exception as exc:
                success=False;error=f"{type(exc).__name__}: {exc}"
            results.append(dict(test=name,case=label,pass_test=success,error=error,seconds=round(time.perf_counter()-start,4)))
    print(json.dumps(dict(phase="selected_existing_tests",case_count=len(results),passed=sum(x["pass_test"] for x in results),
        full_suite_not_run=True,results=results)),flush=True)

def foot_y(fig,leg,shoe):
    recorded=[]
    with patch.object(fig,"fill_poly",lambda cv,p,value=255:recorded.append(np.asarray(p,float).copy())):
        fig.draw_foot(None,leg,shoe=shoe)
    assert len(recorded)>=1
    return float(np.min(np.concatenate(recorded)[:,1]))

def vec(v):return np.asarray(v,float)
def style_metrics(M,slug,n=720):
    rig,cloth,fig,pre,wd,render=M;pr=pre.PRESETS[slug];s=pr.style;p=rig.PROP
    phases=np.arange(n)/n;hip=[];bone=[];shifts=[];flat={};stance_floor=[];want_floor=[];swing_floor=[];tag_flight=0
    rear_swing=[];arm_corr=[]
    for phi in phases:
        pose=rig.build_locomotion_pose(float(phi),s)
        hip.append(pose.hip[1]);tag_flight+=int(not any(leg.contact for leg in pose.legs.values()))
        arm_corr.append((pose.legs["near"].ankle[0]-pose.legs["far"].ankle[0],pose.arms["near"].wrist[0]-pose.arms["far"].wrist[0]))
        for side,leg in pose.legs.items():
            bone.extend([abs(np.linalg.norm(leg.knee-leg.hip)-p.thigh),abs(np.linalg.norm(leg.ankle-leg.knee)-p.shin)])
            a=pose.arms[side]
            bone.extend([abs(np.linalg.norm(a.elbow-a.shoulder)-p.upper_arm),abs(np.linalg.norm(a.wrist-a.elbow)-p.forearm)])
            ref,pitch,tag=rig.foot_track(leg.phase,s);lift=float(rig.foot_lift(leg.phase,s))
            intended=rig.foot_points(leg.hip[0]+float(ref),lift,float(pitch),p)
            delta=leg.ankle-intended[0]
            current_y=foot_y(fig,leg,pr.look.shoe)
            want=dataclasses.replace(leg,ankle=intended[0],heel=intended[1],toe=intended[2])
            if leg.contact:
                shifts.append(np.linalg.norm(delta));stance_floor.append(current_y);want_floor.append(foot_y(fig,want,pr.look.shoe))
                # Only flat contact, same material heel marker (no
                # switching roll contact marker). Distinguish nominal
                # reference from actual output under real world speed.
                if .17<=leg.phase/s.duty<=.61 and abs(leg.pitch)<1e-9:
                    cycle=math.floor(float(phi)+(0. if side=="near" else .5))
                    world_root=s.speed*float(phi)/s.cycle_hz
                    flat.setdefault((side,cycle),[]).append((world_root+leg.heel[0],world_root+intended[1][0]))
            else:
                swing_floor.append(current_y)
                if leg.ankle[0]<leg.hip[0]:rear_swing.append(current_y)
    shifts=np.asarray(shifts);f=np.asarray(stance_floor);want=np.asarray(want_floor);flat=np.asarray([[np.ptp(np.array(x)[:,k]) for k in (0,1)] for x in flat.values() if len(x)>2])
    e=1e-6
    # finite difference left/right at takeoff and next touchdown in
    # physical time; ideal stance reference moves at -speed.
    def xx(t):return float(rig.foot_track(t,s)[0])
    stance_v=(xx(s.duty-e)-xx(s.duty-2*e))/e*s.cycle_hz
    swing_v=(xx(s.duty+2*e)-xx(s.duty+e))/e*s.cycle_hz
    land_v=(xx(1-e)-xx(1-2*e))/e*s.cycle_hz
    touchdown_v=(xx(2*e)-xx(e))/e*s.cycle_hz
    print(json.dumps(dict(phase="civilian_kinematics",preset=slug,stature_units=True,phases=n,stance_samples=len(f),
        bone_length_max_error=float(max(bone)),speed=s.speed,cadence=s.cadence,duty=s.duty,pelvis_height_range=float(np.ptp(hip)),
        nominal_tag_flight_fraction=tag_flight/n,arm_vs_leg_sagittal_correlation=float(np.corrcoef(np.array(arm_corr).T)[0,1]),
        toe_off_reference_velocity_left=stance_v,toe_off_reference_velocity_right=swing_v,
        touchdown_reference_velocity_left=land_v,touchdown_reference_velocity_right=touchdown_v,
        stance_clamped_count=int((shifts>1e-8).sum()),stance_clamp_max=float(shifts.max()),
        stance_actual_drawn_sole_min=float(f.min()),stance_actual_drawn_sole_max=float(f.max()),
        stance_unclamped_drawn_sole_min=float(want.min()),stance_unclamped_drawn_sole_max=float(want.max()),
        stance_actual_penetrating_below_minus_point001=int((f<-.001).sum()),
        stance_actual_floating_above_point001=int((f>.001).sum()),
        stance_nominal_sole_y_always_zero=True,
        flat_contact_actual_heel_world_max_drift=float(flat[:,0].max()),
        flat_contact_nominal_heel_world_max_drift=float(flat[:,1].max()),
        swing_actual_sole_height_max=float(max(swing_floor)),rear_swing_actual_sole_height_max=float(max(rear_swing)) if rear_swing else None,
        note="Observed stature fractions, 0.001 observational screen geometry threshold only, not a biomechanical acceptance threshold")),flush=True)

def cloak_metrics(M):
    rig,cloth,fig,pre,wd,render=M;pr=pre.PRESETS["cloak-wanderer"]
    cr=render.ClipRenderer(pr,640,360,render.RenderOptions(crowd=1));cr.warm_up()
    sim=cr.figs[0]["sim"].cloak
    L=[];display=[];anchor=[];offset=[];area=[]
    for i in range(360):
        cr.advance(1/120);pose=cr.pose_at(cr.t,cr.figs[0]);pts=sim.chain.points;poly=sim.polygon(pose)
        tr=poly[-len(pts):][::-1];seg=sim.chain.seg
        L.extend(np.linalg.norm(np.diff(pts,axis=0),axis=1)/seg)
        display.extend(np.linalg.norm(np.diff(tr,axis=0),axis=1)/seg)
        anchor.append(float(np.linalg.norm(pts[0]-sim.anchor(pose))))
        offset.append(float(np.max(np.linalg.norm(tr-pts,axis=1))))
        area.append(float(.5*abs(np.dot(poly[:,0],np.roll(poly[:,1],-1))-np.dot(poly[:,1],np.roll(poly[:,0],-1)))))
    pose=cr.pose_at(cr.t,cr.figs[0]);a=copy.deepcopy(sim);b=copy.deepcopy(sim)
    basewind=pr.wind;speed=pr.style.speed
    for _ in range(24):
        a.step(pose,1/120,basewind,speed);b.step(pose,1/120,basewind+3.,speed)
    pulse=float(np.linalg.norm(a.chain.points[-1]-b.chain.points[-1]))
    for _ in range(30):
        a.step(pose,1/120,basewind,speed);b.step(pose,1/120,basewind,speed)
    after=float(np.linalg.norm(a.chain.points[-1]-b.chain.points[-1]))
    # Isolate knees/legs while keeping same torso/anchor/state/force.
    legs={side:dataclasses.replace(l, knee=l.knee+vec([.10,.02]),ankle=l.ankle+vec([.08,.02])) for side,l in pose.legs.items()}
    varied=dataclasses.replace(pose,legs=legs);a=copy.deepcopy(sim);b=copy.deepcopy(sim)
    a.step(pose,1/120,basewind,speed);b.step(varied,1/120,basewind,speed)
    same_chain=np.array_equal(a.chain.points,b.chain.points);same_polygon=np.array_equal(a.polygon(pose),b.polygon(varied))
    # Nominal still phase uses an additional warmup time, quantified from
    # the exact public renderer without modifying its schedule.
    phase_errors={}
    for slug,pr1 in pre.PRESETS.items():
        rr=render.ClipRenderer(pr1,128,72,render.RenderOptions(crowd=1));rr.warm_up()
        for _ in range(int(round(pr1.sheet_phase/pr1.style.cycle_hz*60))):rr.advance(1/60)
        phase_errors[slug]=dict(requested=pr1.sheet_phase,actual_main_phase=float((rr.t*rr.style.cycle_hz)%1))
    print(json.dumps(dict(phase="cloak_civilian_secondary_motion",sample_frames_120hz=360,raw_chain_segment_ratio_min=float(min(L)),raw_chain_segment_ratio_max=float(max(L)),
        display_trailing_segment_ratio_min=float(min(display)),display_trailing_segment_ratio_max=float(max(display)),
        max_anchor_error=float(max(anchor)),max_display_trail_difference_stature=float(max(offset)),
        displayed_polygon_area_stature2_range=[float(min(area)),float(max(area))],
        pulse_tip_difference_stature=pulse,same_wind_after_point25s_tip_difference_stature=after,
        isolated_leg_change_same_chain=bool(same_chain),isolated_leg_change_same_display_polygon=bool(same_polygon),
        still_phase_actual_vs_requested=phase_errors,notes="2D chain, anchor and floor; no finite body/layer/self-contact or physical sheet area preservation")),flush=True)

def review_frames(M):
    rig,cloth,fig,pre,wd,render=M;pr=pre.PRESETS["cloak-wanderer"];opts=render.RenderOptions(crowd=1)
    cr=render.ClipRenderer(pr,640,360,opts);cr.warm_up()
    frames=[];phases=[]
    for j in range(4):
        if j:
            for _ in range(round((.25/pr.style.cycle_hz)*120)):cr.advance(1/120)
        ar=cr.frame();assert ar.shape==(360,640,3) and ar.dtype==np.uint8
        frames.append(ar);phases.append(float((cr.t*pr.style.cycle_hz)%1))
    canvas=Image.new("RGB",(1280,720))
    for i,ar in enumerate(frames):canvas.paste(Image.fromarray(ar),(640*(i%2),360*(i//2)))
    buf=io.BytesIO();canvas.save(buf,format="JPEG",quality=92,subsampling=0)
    out=buf.getvalue()
    print(json.dumps(dict(phase="civilian_contact_sheet",preset=pr.slug,frames=len(frames),frame_size=[640,360],actual_phase=phases,
        raw_rgb_sha256=[hashlib.sha256(x.tobytes()).hexdigest() for x in frames],jpeg_sha256=hashlib.sha256(out).hexdigest(),
        sheet_size=[1280,720],silent=True,existing_renderer=True)),flush=True)
    print("IMAGE64 "+base64.b64encode(out).decode(),flush=True)

def run(sources,mode="audit"):
    M=load(sources)
    if mode=="review":review_frames(M);return
    selected_tests(sources,M)
    rig=M[0];root=np.array([0.,.5]);k=rig.two_bone_ik(root,root,rig.PROP.thigh,rig.PROP.shin)
    print(json.dumps(dict(phase="ik_invalid_target_boundary",coincident_target_finite=bool(np.isfinite(k).all()),
        actual_middle_distance=float(np.linalg.norm(k-root)),required_thigh=rig.PROP.thigh,
        contract="two_bone_ik requires reachable target; existing leg caller clamps before IK; finite-only degenerate test is not a valid bone solution")),flush=True)
    for slug in sorted(ALLOWED):style_metrics(M,slug)
    cloak_metrics(M)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,required=True);p.add_argument("--mode",choices=("audit","review"),default="audit");args=p.parse_args()
    sources={k:(args.repo/k).read_text(encoding="utf8") for k in EXPECTED};run(sources,args.mode)

if __name__=="__main__":main()
