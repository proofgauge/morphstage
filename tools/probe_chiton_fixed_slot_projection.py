"""One fixed-valence first-average / sampled-contact projection study.

Only the first lower-chiton average is examined in a scratch diagnostic.
All seven sample slots contribute to a fixed denominator. A projection into
the simultaneous frozen tangent halfspaces is required before emitting any
replacement. No change to thresholds, source material, body or production.
A finite sampled halfspace model is not a full cloth collision solve.
"""
from pathlib import Path
import argparse,json,sys,time
from unittest.mock import patch
import numpy as np
from scipy.sparse import csr_matrix,hstack
from scipy.optimize import linprog
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_chiton_collision_instability as I
m=I.m;q=I.q;d=I.d;c=I.c
EPS=1e-5
# Same existing seven sample positions; no new physical parameters.
BARY=np.array([[1.,0,0],[0,1,0],[0,0,1],[1/3,1/3,1/3],[.5,.5,0],[0,.5,.5],[.5,0,.5]],float)

def frozen_system(events,starts,surface):
    key,X,P,W,actual=I.first_average(events,starts)
    fixed=np.zeros(len(X),np.int32)
    rows=[];cols=[];values=[];rhs=[];source_rows=[]
    # Every sample slot contributes to the denominator, even if its
    # signed gap is over 8 mm or has no nearby vertex. Actual correction
    # numerators are identical to the observed existing first pass.
    for k,e in events.items():
        if k[:2]!=key:continue
        fixed[e["rows"]]+=1
        if e["id"] is None:continue
        b=BARY[k[3]]
        # Frozen existing tangent normal, not an exact body triangle SDF.
        # Verify the real sampled positions match the barycentric slot;
        # float32 center/midpoint rounding is retained in the signed RHS.
        pos=b@X[e["rows"]].astype(float)
        if np.linalg.norm(pos-e["point"].astype(float))>EPS:
            raise AssertionError("wrong material sample")
        n=surface.normals[e["id"]].astype(float)
        for vid,w in zip(e["rows"],b):
            if w==0:continue
            cols.extend([3*int(vid)+j for j in range(3)])
            rows.extend([len(rhs)]*3);values.extend(n*w)
        rhs.append(.008-float(e["signed"]))
        source_rows.append((k[2],k[3]))
    assert np.all(fixed>0)
    mean=(P.astype(float)/fixed[:,None]).reshape(-1)
    A=csr_matrix((values,(rows,cols)),shape=(len(rhs),len(mean)),dtype=float)
    # Duplicated sample constraints are deliberate; each real call is
    # represented and each RHS uses the real original signed query.
    return X,actual,mean,A,np.array(rhs,float),fixed,W,source_rows

def max_violation(A,b,x):
    r=b-A@x
    return float(max(0.,r.max())),int(np.count_nonzero(r>EPS))

def project(A,b,mean,sweeps=240):
    """Hildreth dual coordinate descent (Euclidean projection).

    min ||x-mean||^2 / 2, A x >= b. No contact-count denominator.
    Projection is approximate; only accept if all retained inequalities
    independently satisfy the existing 10um numerical comparison.
    No feasibility or optimality assertion from exhausting sweeps.
    """
    x=mean.copy();dual=np.zeros(len(b));norm=np.asarray(A.multiply(A).sum(1)).reshape(-1)
    assert np.min(norm)>1e-16
    order=np.arange(len(b));hist=[]
    for k in range(sweeps):
        max_change=0.
        for r in order:
            l,h=A.indptr[r],A.indptr[r+1]
            idx=A.indices[l:h];val=A.data[l:h]
            proposal=max(0.,dual[r]+(b[r]-np.dot(val,x[idx]))/norm[r])
            change=proposal-dual[r]
            if change:
                x[idx]+=change*val
                dual[r]=proposal;max_change=max(max_change,abs(change))
        if k==0 or (k+1)%20==0 or k+1==sweeps:
            residual,count=max_violation(A,b,x)
            hist.append(dict(sweep=k+1,max_residual_mm=residual*1000,violation_count=count,max_dual_update_mm=max_change*1000))
            # primal feasibility and numerically settled dual iterations.
            if residual<=EPS and max_change<=EPS:break
    return x,hist

def phase_i(A,b):
    # Minimum uniform nonnegative slack in this frozen sampled tangent
    # model. All displacement variables free; no inference of material
    # or physical infeasibility from this linearized system.
    col=csr_matrix(-np.ones((len(b),1)))
    mat=hstack((-A,col),format="csr")
    objective=np.zeros(A.shape[1]+1);objective[-1]=1.
    sol=linprog(objective,A_ub=mat,b_ub=-b,bounds=[(None,None)]*A.shape[1]+[(0,None)],method="highs",options={"time_limit":40.})
    out=dict(status=int(sol.status),solved=bool(sol.success))
    if sol.success:
        out.update(minimum_uniform_slack_mm=float(sol.x[-1]*1000),
                   checked_max_residual_mm=max_violation(A,b,sol.x[:-1])[0]*1000)
        # Dual certificate for the chosen linear model: A^T y=0,
        # ||y||_1<=1, y>=0, b^T y lower bound to uniform slack.
        y=-np.asarray(sol.ineqlin.marginals,float)
        out.update(dual_nonnegative=bool(np.min(y)>=-1e-9),dual_sum=float(y.sum()),
                   dual_balance_max=float(np.max(abs(A.T@y))),
                   dual_lower_bound_mm=float(b@y*1000))
    return out

def oracle():
    # One scalar clearance: a padded fixed denominator cannot shrink
    # the required correction when projection is certified.
    A=csr_matrix(np.array([[1.,0,0]]));b=np.array([.008])
    x,h=project(A,b,np.array([.008/7,0,0]))
    assert abs(x[0]-.008)<1e-12 and max_violation(A,b,x)[0]<1e-12
    # An opposite inactive boundary still belongs in the sample system.
    # 0.008 <= x <= 0.006 is contradictory; slack lower bound .001.
    O=csr_matrix(np.array([[1.,0,0],[-1.,0,0]]));f=phase_i(O,np.array([.008,-.006]))
    assert f["solved"] and abs(f["minimum_uniform_slack_mm"]-1)<1e-9
    print(json.dumps(dict(phase="oracles",isolated_correction_mm=float(x[0]*1000),padded_mean_mm=.008/7*1000,contradictory_model=f)),flush=True)

def measure(asset,capture,label):
    stage=capture["trace"][2]
    _,events,starts=I.replay(stage)
    X,actual,mean,A,b,fixed,active,source_rows=frozen_system(events,starts,stage["surface"])
    old=(actual.astype(float)-X.astype(float)).reshape(-1)
    start=max_violation(A,b,mean);prev=max_violation(A,b,old)
    print(json.dumps(dict(phase="input",case=label,sample_halfspaces=len(b),unresolved_old_linear_mm=prev[0]*1000,
                          unresolved_old_count=prev[1],fixed_mean_linear_mm=start[0]*1000,fixed_mean_count=start[1],
                          fixed_denominator_min=int(fixed.min()),fixed_denominator_max=int(fixed.max()),
                          old_active_count_max=int(active.max()),all_slot_count=int(fixed.sum()),max_mean_step_mm=float(np.linalg.norm(mean.reshape(-1,3),axis=1).max()*1000))),flush=True)
    # Check feasibility before any attempted update. A positive lower
    # bound on uniform slack means the fixed-normal inequalities alone
    # cannot be met by any displacement; do NOT soften them to continue.
    feasible=phase_i(A,b)
    print(json.dumps(dict(phase="linearized_feasibility",case=label,**feasible)),flush=True)
    if not feasible["solved"] or feasible["minimum_uniform_slack_mm"]>EPS*1000:
        return None,dict(fail="unresolved frozen sample model",feasible=feasible)
    out,history=project(A,b,mean)
    projected=(X.astype(float)+out.reshape(-1,3)).astype(np.float32)
    actual_move=(projected.astype(float)-X.astype(float)).reshape(-1)
    residual,count=max_violation(A,b,actual_move)
    info=dict(phase="projection",case=label,residual_mm=residual*1000,unresolved=count,
              max_displacement_mm=float(np.linalg.norm(actual_move.reshape(-1,3),axis=1).max()*1000),
              histories=history,meets_all_frozen_samples=bool(residual<=EPS))
    print(json.dumps(info),flush=True)
    # No runtime candidate at all unless every frozen sample passes.
    if residual>EPS:return None,dict(fail="projection not feasible in sweep budget",metrics=info)
    return projected,info

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--accelerated-nearest",action="store_true")
    parser.add_argument("--numeric-only",action="store_true")
    args=parser.parse_args();oracle()
    if args.numeric_only:return
    if args.accelerated_nearest:m.use_diagnostic_acceleration()
    a=d.load_gnm_asset();assert a["joint_morphs"]
    scene=m.make_scene("athletic",a,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    A=I.run_case(a,scene,False,True);B=I.run_case(a,scene,True,True)
    for k in ("body","normals","mask","material","indices"):assert q.same(A[k],B[k])
    assert abs(I.compare(A["final"],B["final"])["max_mm"]-40.96957668920373)<1e-8
    p,x=measure(a,A,"fixed_input");z,y=measure(a,B,"rigid_row_input")
    if p is None or z is None:
        print(json.dumps(dict(phase="decision",result="HOLD",both_passed_sample_model=False,output_candidate_applied=False,known_full_material_and_contact_tests_not_weakened=True)),flush=True)
        return
    print(json.dumps(dict(phase="prepared",max_presolve_difference=I.compare(p,z),both_meet_only_frozen_sample_model=True)),flush=True)
    # A merely feasible linearization is insufficient; actual full-body
    # finite contact and material gates are required before any runtime
    # change can be considered. No integration occurs from this script.
    evaluate_full(a,scene,A,B,p,z)

def evaluate_full(a,s,A,B,p,z):
    # Same original call graph, all garments, both input paths.
    # Replace exactly the first average by the certified scratch step;
    # the already verified split then executes the other 3 average
    # passes and six seating passes without changes.
    full=[]
    for label,variant,probe,step in [("fixed",False,A,p),("rigid",True,B,z)]:
        original=c.clear_triangle_interiors;call=[False]
        def wrap(cloth,indices,surface,clearance,passes=4):
            outer=sys._getframe(1).f_locals.get("layer",{})
            if outer.get("name")==I.TARGET and not call[0]:
                call[0]=True
                assert q.same(cloth,probe["trace"][2]["input"])
                return original(step,indices,surface,clearance,passes=passes-1)
            return original(cloth,indices,surface,clearance,passes=passes)
        old=I.run_case(a,s,variant,False)["result"]
        # run_case's instrumentation wraps operator and invokes this from
        # an inner frame. Identify by exact original first-stage input,
        # not array size or a coincidentally named other layer.
        def by_input(cloth,indices,surface,clearance,passes=4):
            if not call[0] and q.same(cloth,probe["trace"][2]["input"]):
                call[0]=True
                assert passes==4 and float(clearance)==.008
                return original(step,indices,surface,clearance,passes=passes-1)
            return original(cloth,indices,surface,clearance,passes=passes)
        with patch.object(c,"clear_triangle_interiors",by_input):
            new=I.run_case(a,s,variant,False)["result"]
        assert call[0]
        ref=q.neutral_source(a,s)
        old_safe=q.report(old,new,ref,"fixed_slot_projection_"+label)
        full.append((old,new,old_safe))
    before=I.compare(m.extract_layer(full[0][0],I.TARGET)["posed"],m.extract_layer(full[1][0],I.TARGET)["posed"])
    after=I.compare(m.extract_layer(full[0][1],I.TARGET)["posed"],m.extract_layer(full[1][1],I.TARGET)["posed"])
    print(json.dumps(dict(phase="decision",result="HOLD",initial_amplification=before,new_amplification=after,
         both_full_no_new_gate_pass=bool(all(x[2] for x in full)),full_material_and_body_checks_executed=True,
         integration=False,reason="Only one discrete actual frame; existing absolute baseline remains failed, and no full artistic or motion acceptance inferred")),flush=True)

if __name__=="__main__":main()
