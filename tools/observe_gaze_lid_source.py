"""Observe prior actual GNM gaze failure before any deformation candidate."""
from __future__ import annotations
import json,math
import numpy as np
from gaze_lid_fixture_context import arguments,load_fixture

def main():
    a=arguments().parse_args();c=load_fixture(a)
    gmask=c["mask"];sk=c["sk"];xyz=c["xyz"];rest=c["rest"];outside=c["outside"]
    socket=c["socket"];orbital=c["orbital"];full=c["full"];skinning=c["skinning"];ray=c["ray"];fit=c["fit_center"]
    print("LID_SOURCE_LABELS",json.dumps(dict(groups=c["group_names"],
      socket_vertices=int(socket.sum()),socket_ext_vertices=int((socket&outside).sum()),
      orbital_ext_vertices=int((orbital&outside).sum()),
      explicitly_lid_tissue_labels=[n for n in c["group_names"] if any(k in n.lower() for k in ("tars","levator","eyelid","canth","fornix","conjunct"))]),sort_keys=True),flush=True)
    def region_sets(side):
        k=(xyz[:,0]*(1 if side==0 else -1)>0)
        ring=c["rings"][side];ctr=c["refs"][side];r=rest[:,2]-ctr[2]
        return {"socket_all":np.flatnonzero(socket&k),"socket_front":np.flatnonzero(socket&k&(r>=0)),
          "socket_front_nonexterior":np.flatnonzero(socket&k&(r>=0)&~outside),
          "socket_ext":np.flatnonzero(socket&k&outside),"socket_ext_front":np.flatnonzero(socket&k&outside&(r>=0)),
          "outer_ring":ring,"exterior_near_shell":c["outer"][side]}
    for side in (0,1):
        sets=region_sets(side);ctr=c["refs"][side]
        print("LID_REGION",side,json.dumps({n:dict(vertices=len(ids),
          rest_front_range_mm=[float(np.min(rest[ids,2]-ctr[2])*1000),float(np.max(rest[ids,2]-ctr[2])*1000)])
          for n,ids in sets.items() if len(ids)},sort_keys=True),flush=True)
    selected=(0.,.141,.1471,.147,.52)
    for t0 in selected:
        t=min(full,key=lambda t:abs(t-t0));assert abs(t-t0)<1e-9
        p,j,R,jh,Rh,target=full[t];g=skinning(j,R);ref=skinning(jh,Rh)
        assert np.array_equal(g[c["nonocular"]],ref[c["nonocular"]])
        P,cc=c["contacts"](g);Q,rc=c["contacts"](ref)
        for side in (0,1):
            cf,ef=c["subsets"][side];ids=np.unique(cf)
            x=fit(ref[ids]);y=fit(g[ids]);s0=ray(x,ref[cf]);s1=ray(y,g[cf])
            sets=region_sets(side);r={}
            for n,ids in sets.items():
                if not len(ids):continue
                q=ref[ids].astype(np.float64)-x;u=g[ids].astype(np.float64)-y
                d0=np.linalg.norm(q,axis=1);d1=np.linalg.norm(u,axis=1)
                base=d0-s0.radii(q);current=d1-s1.radii(u);delta=base-current
                if not np.isfinite(delta).all():raise ValueError("Unresolved source shell ray")
                r[n]=dict(count=len(ids),baseline_mm=[float(base.min()*1000),float(base.max()*1000)],
                          current_mm=[float(current.min()*1000),float(current.max()*1000)],
                          needed_radial_mm=[float(delta.min()*1000),float(delta.max()*1000)],
                          needed_abs_p95_mm=float(np.quantile(np.abs(delta),.95)*1000),
                          new_deep_count=int(((current<-.0002)&(current-base<-.0002)).sum()))
            # Identify exactly which anatomical source surface is failing,
            # not an inferred medical tissue label, and which face corners
            # would be touched by the fixed candidate support.
            pairs=P[side][0][0];old=Q[side][0][0]
            new=c["hitset"](pairs)-c["hitset"](old);nf=sk[np.array(sorted(new),dtype=int)]
            e=set(map(int,sets["socket_front"]))|set(map(int,sets["exterior_near_shell"]))|set(map(int,sets["outer_ring"]))
            covered=np.isin(nf,list(e))
            r["new_cornea_exterior_faces"]=dict(count=len(nf),socket=int(socket[nf].any(1).sum()),
               all_vertices_in_anterior_support=int(covered.all(1).sum()),some_vertices_in_anterior_support=int(covered.any(1).sum()))
            print("LID_RELATIVE_OBSERVATION",t,side,json.dumps(dict(center_relative_shift_mm=float(np.linalg.norm(y-x)*1000),
              all_regions=r),sort_keys=True),flush=True)
    print("LID_OBSERVATION_DONE",len(selected),"same_pose_nonocular_exact",flush=True)
if __name__=="__main__":main()
