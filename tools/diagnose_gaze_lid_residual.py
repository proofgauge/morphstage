"""Cause audit of the ONE immutable passive follow candidate, no retuning."""
import json
import numpy as np
from gaze_lid_fixture_context import arguments,load_fixture
from diagnose_gaze_lid_follow import support,deform

BARY=np.array([[1,0,0],[0,1,0],[0,0,1],[.5,.5,0],[.5,0,.5],[0,.5,.5],[1/3,1/3,1/3]],np.float64)
def main():
    args=arguments().parse_args();c=load_fixture(args)
    S,mask,_=support(c);n=len(mask);w=np.zeros(n,np.float64)
    for row in S:w[row["ids"]]=row["w"]
    full=c["full"];skin=c["sk"];skim=c["skinning"];outside=c["outside"];socket=c["socket"];ray=c["ray"];fit=c["fit_center"]
    p,j,R,jh,Rh,target=full[min(full)];P0,rc0=c["contacts"](skim(j,R))
    for t0 in (0.,.141,.1471,.52):
        t=min(full,key=lambda t:abs(t-t0));assert abs(t-t0)<1.e-9
        p,j,R,jh,Rh,target=full[t];g=skim(j,R);ref=skim(jh,Rh);new,_=deform(c,g,ref,S)
        assert np.array_equal(new[~mask],g[~mask]) and np.array_equal(new[~c["nonocular"]],g[~c["nonocular"]])
        P,pc=c["contacts"](new);Q,qc=c["contacts"](ref)
        for side,(cf,ef) in enumerate(c["subsets"]):
            ctr0=fit(ref[np.unique(cf)]);ctr1=fit(g[np.unique(cf)])
            for shell,F in enumerate((cf,ef)):
                newfaces=(c["hitset"](P[side][shell][0])-c["hitset"](Q[side][shell][0])) | (c["hitset"](P[side][shell][0])-c["hitset"](P0[side][shell][0]))
                ids=np.array(sorted(newfaces),dtype=int)
                if not len(ids):
                    print("LID_RESIDUAL",t,side,shell,json.dumps(dict(new_exterior_faces=0)),flush=True);continue
                fs=skin[ids];weights=w[fs]
                s0=ray(ctr0,ref[F]);s1=ray(ctr1,g[F])
                v0=np.einsum("ij,fjk->fik",BARY,ref[fs].astype(np.float64))
                v1=np.einsum("ij,fjk->fik",BARY,new[fs].astype(np.float64))
                q0=v0.reshape(-1,3)-ctr0;q1=v1.reshape(-1,3)-ctr1
                rho0=s0.radii(q0);rho1=s1.radii(q1)
                if not np.isfinite(rho0).all() or not np.isfinite(rho1).all():
                    residual=dict(missed_shell_ray_count=int((~np.isfinite(rho0)|~np.isfinite(rho1)).sum()))
                else:
                    d0=np.linalg.norm(q0,axis=1)-rho0;d1=np.linalg.norm(q1,axis=1)-rho1;delta=(d1-d0).reshape(-1,7)*1000
                    residual=dict(vertex_clearance_delta_range_mm=[float(delta[:,:3].min()),float(delta[:,:3].max())],
                       interior_probe_clearance_delta_range_mm=[float(delta[:,3:].min()),float(delta[:,3:].max())],
                       full_weight_vertex_abs_delta_mm=None if not np.any(weights==1) else float(np.abs(delta[:,:3][weights==1]).max()))
                print("LID_RESIDUAL",t,side,shell,json.dumps(dict(new_exterior_faces=len(fs),socket_faces=int(socket[fs].any(1).sum()),
                    full_weight_faces=int((weights==1).all(1).sum()),partial_weight_faces=int(((weights>0).any(1)&~(weights==1).all(1)).sum()),
                    all_zero_faces=int((weights==0).all(1).sum()),anchor_touch_faces=int(np.isin(fs,S[side]["anchors"]).any(1).sum()),
                    **residual),sort_keys=True),flush=True)
    print("LID_RESIDUAL_PROBE_DONE",flush=True)
if __name__=="__main__":main()
