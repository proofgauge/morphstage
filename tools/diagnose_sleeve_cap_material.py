"""Read-only real-GNM sleeve-cap material/armhole experiment.

This is a diagnostic, **not a renderer or a production garment generator**.
It deliberately reports the rejected proposed geometry against the old actual
mesh; the existing wardrobe, source mapping, rig and collision solver are
untouched. No asset download or output file is requested. Run from a prepared
official runtime pack. Nonzero exit means the experiment failed a measured
static safety or dimensional gate.
"""
import sys,time,json,heapq
from pathlib import Path
from collections import defaultdict
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from diagnose_business_sleeve import evaluate_case,summarize,skin_group,arm_chain,arm_progress
from lib.gnm_io import apply_morphs
from lib.scene import load_scene
from lib.wardrobe import resolve_wardrobe,build_wardrobe
from lib.lbs import euler_xyz_matrix,recompute_normals
from lib import collide
from sleeve_face_grid_diagnostic import SkinFaceGrid
def main():
    CLIPS=('idle','pray_orans')
    cases={clip:evaluate_case(clip,.36) for clip in CLIPS};asset=cases['idle']['evaluated']['asset'];names=asset['manifest']['jointNames'];src=cases['idle']['sources'];scene=load_scene(ROOT / 'presets/business_portrait.json')
    neutral_top=next(x for x in build_wardrobe(asset,apply_morphs(asset,scene['character']['morphs'],{}),resolve_wardrobe(scene['character'])) if x['name']=='top')
    neutral=neutral_top['positions'].astype(np.float64);tri=neutral_top['indices'].reshape(-1,3).astype(np.int64)
    assert np.array_equal(src,neutral_top['sources'])
    for case in cases.values():
        assert np.array_equal(src,case['sources'])
        assert np.array_equal(neutral_top['indices'],case['indices'])
    bind=asset['joint_bind'];chain=arm_chain(bind,names,'left');axis=(chain[1]-chain[0])/np.linalg.norm(chain[1]-chain[0]);u=np.array([0.,0.,1.]);u-=axis*np.dot(axis,u);u/=np.linalg.norm(u);v=np.cross(axis,u)
    progress=arm_progress(asset['positions'][src],chain);arm,hand,_=skin_group(asset,'left')
    allowed=(arm[src]>.5)&(hand[src]<.5)&(progress>=.08)&(progress<=.44)
    patch_tri=tri[np.all(allowed[tri],axis=1)]
    pairs=np.sort(np.concatenate([patch_tri[:,[0,1]],patch_tri[:,[1,2]],patch_tri[:,[2,0]]]),axis=1)
    edges,count=np.unique(pairs,axis=0,return_counts=True);assert not np.any(count>2)
    boundary=edges[count==1];badj=defaultdict(set)
    for a,b in boundary:badj[int(a)].add(int(b));badj[int(b)].add(int(a))
    assert all(len(x)==2 for x in badj.values())
    loops=[];seen=set()
    for start in sorted(badj):
        if start in seen:continue
        seq=[start];prev=None;current=start
        while True:
            nxt=next(x for x in sorted(badj[current]) if x!=prev)
            if nxt==start:break
            seq.append(nxt);prev,current=current,nxt
        seen.update(seq);loops.append(np.asarray(seq))
    assert len(loops)==2
    loops.sort(key=lambda q:float(progress[q].mean()))
    def order(loop):
        q=neutral[loop]-neutral[loop].mean(axis=0)
        theta=np.arctan2(q@v,q@u)
        start=int(np.argmin(np.abs(theta)))
        ids=np.roll(loop,-start)
        p=neutral[ids]-neutral[ids].mean(axis=0);x,y=p@u,p@v
        signed=np.dot(x,np.roll(y,-1))-np.dot(y,np.roll(x,-1))
        if signed<0:ids=np.concatenate([ids[:1],ids[:0:-1]])
        return ids
    root,outer=map(order,loops)
    region=np.unique(patch_tri);boundary_ids=np.concatenate([root,outer]);inside=np.setdiff1d(region,boundary_ids)
    assert len(set(root)&set(outer))==0
    print('annulus',len(region),'triangles',len(patch_tri),'root',len(root),'outer',len(outer),'interior',len(inside),flush=True)
    def loop_chart(ids):
        length=np.linalg.norm(neutral[np.roll(ids,-1)]-neutral[ids],axis=1)
        return np.r_[0,np.cumsum(length)]/length.sum(),float(length.sum())
    rt,rl=loop_chart(root);ot,ol=loop_chart(outer)
    def sample_loop(ids,t,points,phase):
        closed=np.vstack([points[ids],points[ids[0]]]);fraction=np.mod(phase,1)
        return np.stack([np.interp(fraction,t,closed[:,k]) for k in range(3)],axis=1)
    print('boundary perimeter neutral mm',rl*1000,ol*1000,flush=True)
    for clip,case in cases.items():
        for stage in ('precollision','final'):
            p=case[stage]
            lens=[float(np.linalg.norm(p[np.roll(ids,-1)]-p[ids],axis=1).sum()*1000) for ids in (root,outer)]
            print('PERIMETER',clip,stage,lens,flush=True)
    # Actual neutral geodesic lengths between corresponding material loop vertices.
    adj=defaultdict(list)
    for a,b in edges:
        length=float(np.linalg.norm(neutral[a]-neutral[b]));adj[int(a)].append((int(b),length));adj[int(b)].append((int(a),length))
    def shortest(a,b):
        queue=[(0.,int(a))];dist={int(a):0.}
        while queue:
            d,i=heapq.heappop(queue)
            if i==b:return d
            if d>dist[i]:continue
            for j,l in adj[i]:
                if d+l<dist.get(j,float('inf')):dist[j]=d+l;heapq.heappush(queue,(d+l,j))
        return float('inf')
    paired=[]
    for j,phase in zip(outer,ot[:-1]):
        arc_distance=np.minimum(np.abs(rt[:-1]-phase),1-np.abs(rt[:-1]-phase))
        i=root[int(np.argmin(arc_distance))];material=shortest(i,j)
        paired.append((int(i),int(j),material))
    print('geodesic material mm range',float(min(x[2] for x in paired)*1000),float(max(x[2] for x in paired)*1000),flush=True)
    for clip,case in cases.items():
        p=case['final'];ratio=[float(np.linalg.norm(p[b]-p[a])/length) for a,b,length in paired]
        print('CHORD_TO_NEUTRAL_MATERIAL',clip,'max',max(ratio),'p95',float(np.percentile(ratio,95)),'crossing1',sum(x>1 for x in ratio),flush=True)
    # Harmonic annular material coordinates. Root and distal loops carry actual
    # normalized rest circumference; theta interpolation is periodic.
    chart=np.zeros((len(src),3),dtype=np.float64)
    for ids,t,val in ((root,rt,0.),(outer,ot,1.)):
        chart[ids,0]=val;chart[ids,1]=np.cos(2*np.pi*t[:-1]);chart[ids,2]=np.sin(2*np.pi*t[:-1])
    index={int(i):k for k,i in enumerate(inside)}
    A=np.zeros((len(inside),len(inside)));B=np.zeros((len(inside),3))
    for i in inside:
        row=index[int(i)]
        for j,dist in adj[int(i)]:
            weight=1/max(dist,.0005)
            A[row,row]+=weight
            if j in index:A[row,index[j]]-=weight
            else:B[row]+=weight*chart[j]
    chart[inside]=np.linalg.solve(A,B)
    t=chart[region,0];phase=np.mod(np.arctan2(chart[region,2],chart[region,1])/(2*np.pi),1)
    # Enforce exact boundary arc parameters.
    phase_by_source={int(i):float(p) for i,p in zip(root,rt[:-1])};phase_by_source.update({int(i):float(p) for i,p in zip(outer,ot[:-1])})
    for n,i in enumerate(region):
        if i in phase_by_source:phase[n]=phase_by_source[int(i)]
    print('harmonic chart range t',float(t.min()),float(t.max()),'min periodic norm',float(np.linalg.norm(chart[region,1:],axis=1).min()),flush=True)
    ref0=sample_loop(root,rt,neutral,phase);ref1=sample_loop(outer,ot,neutral,phase);base_ref=(1-t[:,None])*ref0+t[:,None]*ref1
    residual=neutral[region]-base_ref
    # Rotation interpolation transports neutral residuals with the shoulder/arm
    # frames, rather than applying body skinning at interior sleeve-cap vertices.
    def interpolate_rotations(first,second,t):
        relative=first.T@second
        angle=float(np.arccos(np.clip((np.trace(relative)-1)/2,-1,1)))
        if angle<1e-8:return np.broadcast_to(first,(len(t),3,3))
        skew=(relative-relative.T)/(2*np.sin(angle))
        return np.stack([first@(np.eye(3)+np.sin(angle*z)*skew+(1-np.cos(angle*z))*(skew@skew)) for z in t])
    # Independent neutral root material ring. Derive its support orientation from
    # the neutral root seam's observed blend of shoulder/arm influences; the pivot
    # is the actual moving humerus root, not an invented anatomical joint.
    joint_arm=names.index('left_arm');joint_shoulder=names.index('left_shoulder')
    root_skin=asset['skin_index'][src[root]];root_weights=asset['skin_weight'][src[root]]
    wa=np.sum(np.where(root_skin==joint_arm,root_weights,0),axis=1);ws=np.sum(np.where(root_skin==joint_shoulder,root_weights,0),axis=1)
    support=float(np.mean(np.divide(wa,wa+ws,out=np.zeros_like(wa),where=wa+ws>1e-8)))
    print('root measured arm support blend',support,flush=True)
    all_pairs=np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1)
    all_edges=np.unique(all_pairs,axis=0)
    full_adj=defaultdict(list)
    for a,b in all_edges:
        length=float(np.linalg.norm(neutral[a]-neutral[b]))
        full_adj[int(a)].append((int(b),length));full_adj[int(b)].append((int(a),length))
    region_set=set(map(int,region));band=set();front=set(map(int,root))
    # Short neutral-mesh transition to the torso; leave cuff and opposite side
    # completely outside the material-cap change.
    for _ in range(4):
        front={j for i in front for j,_ in full_adj[i] if j not in region_set and j not in band and neutral[j,0]>0}
        band |= front
    band=np.asarray(sorted(band))
    bi={int(i):row for row,i in enumerate(band)}
    BA=np.zeros((len(band),len(band)))
    for i in band:
        row=bi[int(i)]
        for j,dist in full_adj[int(i)]:
            weight=1/max(dist,.0005);BA[row,row]+=weight
            if j in bi:BA[row,bi[j]]-=weight
    print('seam transition band verts',len(band),flush=True)
    proposed={}
    for clip,case in cases.items():
        old=case['final'].astype(np.float64);body,normals=case['body'],case['normals']
        ev=case['evaluated'];Q=euler_xyz_matrix(*np.deg2rad(ev['pose'].orient))
        shoulder_rot=Q@ev['rotations'][joint_shoulder];arm_rot=Q@ev['rotations'][joint_arm]
        # Solve only the cap support frame within shoulder-to-arm rotation. The
        # neutral material centerline length is not changed for a pose; choose the
        # closest frame to the measured nominal support that respects its chord.
        center_rest=float(np.linalg.norm(neutral[outer].mean(axis=0)-neutral[root].mean(axis=0)))
        distal_center=old[outer].mean(axis=0)
        rotations=interpolate_rotations(shoulder_rot,arm_rot,np.linspace(0,1,101))
        root_center_neutral=neutral[root].mean(axis=0)-bind[joint_arm]
        roots=np.einsum('nij,j->ni',rotations,root_center_neutral)+case['world_joints'][joint_arm]
        chords=np.linalg.norm(roots-distal_center,axis=1)
        feasible=np.flatnonzero(np.abs(chords-center_rest)<=.01*center_rest)
        index=int(feasible[np.argmin(np.abs(feasible/100-support))]) if len(feasible) else int(np.argmin(np.abs(chords-center_rest)))
        support_rot=rotations[index]
        print('SUPPORT_CONSTRAINT',clip,'neutral nominal',support,'chosen',index/100,'chord/rest',chords[index]/center_rest,'feasible',len(feasible),flush=True)
        root_target=(neutral[root]-bind[joint_arm])@support_rot.T+case['world_joints'][joint_arm]
        boundary_target=old.copy();boundary_target[root]=root_target
        # Transport neutral cross-section profiles rigidly while a bowed centerline
        # stores the material length when root and distal centers move closer.
        cn0=neutral[root].mean(axis=0);cn1=neutral[outer].mean(axis=0)
        cp0=root_target.mean(axis=0);cp1=old[outer].mean(axis=0)
        center_rest=float(np.linalg.norm(cn1-cn0));chord=cp1-cp0;d=float(np.linalg.norm(chord))
        if d<1e-8:raise ValueError('degenerate cap axis')
        center_axis=chord/d
        mid=(cp0+cp1)*.5
        hips=case['world_joints'][names.index('hips')];neck=case['world_joints'][names.index('neck')]
        torso=neck-hips;along=np.clip(np.dot(mid-hips,torso)/np.dot(torso,torso),0,1)
        outward=mid-(hips+along*torso);outward-=center_axis*np.dot(outward,center_axis)
        outward/=max(float(np.linalg.norm(outward)),1e-10)
        grid_t=np.linspace(0,1,129)
        def arclen(h):
            p=cp0+grid_t[:,None]*chord+np.sin(np.pi*grid_t)[:,None]*h*outward
            length=np.linalg.norm(np.diff(p,axis=0),axis=1)
            return np.r_[0,np.cumsum(length)]
        loh,hih=0.,center_rest
        if d<center_rest:
            for _ in range(40):
                h=(loh+hih)/2
                if arclen(h)[-1]<center_rest:loh=h
                else:hih=h
            bow=(loh+hih)/2
        else:bow=0.
        log=arclen(bow);ucoord=np.interp(t,log/log[-1],grid_t)
        centerline=cp0+ucoord[:,None]*chord+np.sin(np.pi*ucoord)[:,None]*bow*outward
        neutral_centerline=cn0+t[:,None]*(cn1-cn0)
        frames=interpolate_rotations(support_rot,arm_rot,t)
        shape_ref=neutral[region]-neutral_centerline
        outer_rigid=cp1+(neutral[outer]-cn1)@arm_rot.T
        outer_delta=np.zeros_like(neutral);outer_delta[outer]=old[outer]-outer_rigid
        fade=np.clip((t-.65)/.35,0,1);fade=fade*fade*(3-2*fade)
        shaped=centerline+np.einsum('nij,nj->ni',frames,shape_ref)+fade[:,None]*sample_loop(outer,ot,outer_delta,phase)
        print('MATERIAL_CENTERLINE',clip,'rest/chord/arc/bow mm',center_rest*1000,d*1000,log[-1]*1000,bow*1000,flush=True)
        pre=old.copy();pre[region]=shaped;pre[root]=root_target;pre[outer]=old[outer]
        # Harmonic displacement from the material armhole into the fixed torso
        # shell, using the actual seam as a shared boundary rather than a gap.
        BB=np.zeros((len(band),3))
        for i in band:
            row=bi[int(i)]
            for j,dist in full_adj[int(i)]:
                if j in region_set:BB[row]+=(pre[j]-old[j])/max(dist,.0005)
        if len(band):pre[band]=old[band]+np.linalg.solve(BA,BB)
        move_ids=np.unique(np.concatenate([inside,root,band]))
        # Preserve old mapped-source and lower-shell hard clearances.
        out=collide.project_against_sources(pre,body,normals,src,collide.BODY_CLEARANCE)
        for layer in ev['layers']:
            rank=collide.garment_rank(layer['name'])
            if rank is not None and rank<2 and collide.stays_under_outer(layer['name']):
                if layer.get('sources') is None:raise RuntimeError('unmatched inner')
                out=collide.enforce_outer_shell(out,src,layer['posed'],layer['sources'],body,normals,collide.SHELL_LAYER_CLEARANCE)
        out=collide.project_against_sources(out,body,normals,src,collide.BODY_CLEARANCE);out[:,1]=np.maximum(out[:,1],.012)
        inactive=np.ones(len(src),bool);inactive[move_ids]=False;out[inactive]=old[inactive]
        perimeter=lambda p:float(np.linalg.norm(p[np.roll(root,-1)]-p[root],axis=1).sum()*1000)
        chord_ratio=[float(np.linalg.norm(pre[b]-pre[a])/length) for a,b,length in paired]
        print('NEW_SEAM',clip,'perim pre/final',perimeter(pre),perimeter(out),'chord_max',max(chord_ratio),'above_material',sum(x>1 for x in chord_ratio),'source min',float(collide.source_gaps(out,body,normals,src).min()),'source max correction mm',float(np.linalg.norm(out[move_ids]-pre[move_ids],axis=1).max()*1000),flush=True)
        proposed[clip]={**case,'precollision':pre,'final':out}
    old=summarize(cases,.36);new=summarize(proposed,.36)
    for clip in CLIPS:
        a=old['sides']['left']['poses'][clip]['stages']['final'];b=new['sides']['left']['poses'][clip]['stages']['final']
        print('SEAM_DIMENSIONS',clip,{'old_arc':a['track_arc_length_mm'],'new_arc':b['track_arc_length_mm'],'old_width':a['section_widths_mm'],'new_width':b['section_widths_mm'],'old_edge95':a['common_edge_length_ratio_to_same_pose_rest']['p95'],'new_edge95':b['common_edge_length_ratio_to_same_pose_rest']['p95']},flush=True)

    # This diagnostic must not call a dimension-only improvement safe.
    left_idle = new['sides']['left']['poses']['idle']['stages']['final']
    left_orans = new['sides']['left']['poses']['pray_orans']['stages']['final']
    dimension_ok = (
        abs(left_orans['track_arc_length_mm'] / left_idle['track_arc_length_mm'] - 1) <= .03
        and all(abs(a/b-1) <= .03 for a,b in zip(left_orans['section_widths_mm']['0.2'],left_idle['section_widths_mm']['0.2']))
        and abs(np.linalg.norm(proposed['pray_orans']['final'][np.roll(root,-1)]-proposed['pray_orans']['final'][root],axis=1).sum()
                /np.linalg.norm(proposed['idle']['final'][np.roll(root,-1)]-proposed['idle']['final'][root],axis=1).sum()-1) <= .03
    )
    source_gap_ok = all(
        float(collide.source_gaps(case['final'],case['body'],case['normals'],src).min()) >= collide.BODY_CLEARANCE-1e-4
        for case in proposed.values()
    )
    fixed_dimensions_ok = True
    for side in ('left','right'):
        for clip in CLIPS:
            before = old['sides'][side]['poses'][clip]['stages']['final']
            after = new['sides'][side]['poses'][clip]['stages']['final']
            if side == 'right':
                fixed_dimensions_ok &= abs(after['track_arc_length_mm']/before['track_arc_length_mm']-1) <= .02
            for section in (('0.2','0.5','0.9') if side=='right' else ('0.5','0.9')):
                fixed_dimensions_ok &= all(abs(a/b-1)<=.02 for a,b in zip(after['section_widths_mm'][section],before['section_widths_mm'][section]))
            fixed_dimensions_ok &= new['sides'][side]['poses'][clip]['hand_dominant_top_sources'] == 0
            fixed_dimensions_ok &= new['sides'][side]['poses'][clip]['finger_dominant_top_sources'] == 0
    unsafe = not (dimension_ok and source_gap_ok and fixed_dimensions_ok)
    print('STATIC_DIMENSION_GATE', dimension_ok, 'source', source_gap_ok, 'fixed dimensions/source', fixed_dimensions_ok, flush=True)
    parts=asset['parts'];skin_tri=np.asarray(parts['skin'] if 'skin' in parts else parts['idx_skin']).reshape(-1,3)
    for clip in CLIPS:
        baseline=cases[clip];case=proposed[clip];body,normals=case['body'],case['normals'];skin=asset['masks']['skin']
        surface=collide.body_surface(body,normals,skin);global_skin=np.flatnonzero(skin)
        grid=SkinFaceGrid(body,skin_tri,recompute_normals(body,asset['indices']));cache={}
        def witness(point):
            key=tuple(map(float,point))
            if key not in cache:
                hit=surface.nearest(point,collide.SEARCH_RADIUS);cache[key]=None if hit is None else grid.nearest(point,int(global_skin[hit[0]]),hit[1])
            return cache[key]
        before=baseline['final'];after=case['final'];moved=np.linalg.norm(after-before,axis=1)>1e-7
        samples=[('vertex',np.asarray([i])) for i in np.flatnonzero(moved)]+[('edge',e) for e in all_edges[np.any(moved[all_edges],axis=1)]]+[('center',q) for q in tri[np.any(moved[tri],axis=1)]]
        stats={'distance_bad':0,'signed_bad':0,'new_inside':0,'ambiguous':0,'missing':0,'inversion':0,'checked':0,'layer_bad':0}
        for kind,ids in samples:
            old=before[ids].mean(axis=0);new=after[ids].mean(axis=0)
            if np.linalg.norm(new-old)<=1e-7:continue
            x,y=witness(old),witness(new);stats['checked']+=1
            if x is None or y is None:stats['missing']+=1;continue
            if y.distance<min(collide.BODY_CLEARANCE,x.distance)-1.1e-5:stats['distance_bad']+=1
            if y.signed is None or x.signed is None:stats['ambiguous']+=1
            elif y.signed<min(collide.BODY_CLEARANCE,x.signed)-1.1e-5:stats['signed_bad']+=1
            if x.signed is None and y.signed is not None and y.signed< -1.1e-5:stats['new_inside']+=1
        for ids in tri[np.any(moved[tri],axis=1)]:
            def cross(points):return np.cross(points[ids[1]]-points[ids[0]],points[ids[2]]-points[ids[0]])
            ref,old,new=cross(baseline['precollision']),cross(before),cross(after)
            if np.linalg.norm(ref)>1e-10 and np.dot(ref,old)>0 and np.dot(ref,new)<=0:stats['inversion']+=1
        topgap=dict(zip(map(int,src),collide.source_gaps(after,body,normals,src)))
        for layer in baseline['evaluated']['layers']:
            rank=collide.garment_rank(layer['name']);other=layer.get('sources')
            if rank is None or rank==2 or other is None:continue
            for source,gap in zip(other,collide.source_gaps(layer['posed'],body,normals,other)):
                i=int(source)
                if i in topgap:
                    clearance=(gap-topgap[i]) if rank>2 else (topgap[i]-gap)
                    if clearance<collide.SHELL_LAYER_CLEARANCE-1e-4:stats['layer_bad']+=1
        print('TRUE_SEAM_SAFETY',clip,json.dumps(stats),flush=True)
        unsafe = unsafe or any(stats[key] for key in ('distance_bad','signed_bad','new_inside','missing','inversion','layer_bad'))
    print('NO-GO: candidate not safe or not dimensionally stable' if unsafe else 'Static diagnostic gates only; not production acceptance', flush=True)
    return 1 if unsafe else 0


if __name__ == '__main__':
    raise SystemExit(main())
