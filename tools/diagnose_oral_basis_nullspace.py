"""Exact-source lower-face 150-mode nullspace necessity, no new pose or mesh.
Use numerical SVD and an exact finite-field rank certificate for full rank.
Protected source entries are IEEE float32 dyadic rationals, never treated
as near-zero tolerance for production geometry.
"""
from __future__ import annotations
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
import scipy
from scipy.linalg import qr
WEIGHTS="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
BODY="5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7"
BASE="23af18dfc4d1536fd2f43637fc98df574e78aebf4305c34652d208ac157345a0"
PRIME=2147483647 # Mersenne prime, products fit signed int64
def shafile(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def digest(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def mod_float32(a,prime=PRIME):
    """Exact map finite binary32 rationals into F_p, p odd.
    Convert binary mantissa and exponent, including signed subnormals.
    No float decimal rounding enters the certificate.
    """
    x=np.ascontiguousarray(a,dtype="<f4")
    if not np.isfinite(x).all():raise ValueError("Nonfinite basis")
    b=x.view("<u4");ex=((b>>23)&255).astype(np.int64);m=(b&0x7fffff).astype(np.int64)
    m+=np.where(ex==0,0,1<<23)
    powtab=np.array([pow(2,-149 if k==0 else k-150,prime) for k in range(255)],dtype=np.int64)
    v=(m*powtab[ex])%prime
    return np.where((b>>31)!=0,(-v)%prime,v).astype(np.int64)
def mod_rank(matrix,prime=PRIME):
    a=mod_float32(matrix,prime);n,k=a.shape;rank=0
    for col in range(k):
        rows=np.flatnonzero(a[rank:,col])
        if not len(rows):continue
        j=rank+int(rows[0]);a[[rank,j]]=a[[j,rank]]
        inv=pow(int(a[rank,col]),-1,prime)
        a[rank]=(a[rank]*inv)%prime
        if rank+1<n:
            z=a[rank+1:,col].copy()
            a[rank+1:]=(a[rank+1:]-z[:,None]*a[rank])%prime
        rank+=1
        if rank==n:break
    return rank
def selftest():
    p=PRIME
    tiny=np.nextafter(np.float32(0),np.float32(1))
    x=np.array([0.,-0.,1.,-1.,.5,-.5,tiny,-tiny],np.float32)
    assert mod_float32(x[None])[0].tolist()==[0,0,1,p-1,pow(2,-1,p),(-pow(2,-1,p))%p,pow(2,-149,p),(-pow(2,-149,p))%p]
    A=np.array([[1.,.5,-.25],[2.,1.,-.5],[0.,0.,1.]],np.float32)
    assert mod_rank(A)==2 and mod_rank(np.eye(150,dtype=np.float32))==150
    print("NULLSPACE_EXACT_MODULAR_TEST_OK",flush=True)
def build_matrix(basis,mask):
    ids=np.flatnonzero(mask);M=np.ascontiguousarray(basis[:,ids,:].transpose(1,2,0).reshape(-1,basis.shape[0]))
    rows=np.stack((np.repeat(ids,3),np.tile(np.arange(3),len(ids))),axis=1)
    live=np.any(M!=0,axis=1)
    return M[live],rows[live],len(ids)
def inspect(name,basis,mask):
    a,rows,nverts=build_matrix(basis,mask);k=basis.shape[0]
    if not len(a):
        r=dict(name=name,source_vertices=nverts,nonzero_coordinate_rows=0,svd_rank=0,numeric_nullity=k,
            exact_all_coefficients_unconstrained_by_block=True,modular_rank_lower_bound=0,full_exact_rank_certified=False)
        print("NULLSPACE_BLOCK",json.dumps(r,sort_keys=True),flush=True);return r,np.zeros((0,k),np.float64),np.eye(k)
    A=a.astype(np.float64)
    # full_matrices=False gives a square right frame for this tall matrix;
    # for the rare shorter block, complete only the small right nullspace.
    s=np.linalg.svd(A,compute_uv=False)
    tol=max(A.shape)*np.finfo(np.float64).eps*s[0]
    rank=int((s>tol).sum());report=dict(name=name,source_vertices=nverts,nonzero_coordinate_rows=len(a),
        svd_rank=rank,numeric_nullity=k-rank,sv_min_mm=float(s[-1]*1000),sv_max_mm=float(s[0]*1000),
        svd_tolerance_mm=float(tol*1000),singular_values_tail_mm=(s[-min(len(s),8):]*1000).tolist(),
        exact_zero_columns=int((~np.any(a!=0,axis=0)).sum()),condition_upper=None if s[-1]==0 else float(s[0]/s[-1]))
    # QR pivoting merely selects a small witness. Exact certificate is
    # mod-p elimination on ORIGINAL float32 entries, never QR-rounded data.
    _,_,which=qr(A.T,mode="economic",pivoting=True,check_finite=False)
    count=min(k,len(which));sel=np.asarray(which[:count],dtype=np.int64)
    witness=a[sel];rankmod=mod_rank(witness)
    report.update(witness_shape=list(witness.shape),modular_prime=PRIME,modular_rank_lower_bound=int(rankmod),
        full_exact_rank_certified=bool(rankmod==k),witness_source_vertex_axis_sha256=digest(rows[sel].astype("<i4")),
        witness_float32_sha256=digest(witness.astype("<f4")),float64_rank_lower_stability_ratio=float(s[-1]/tol))
    print("NULLSPACE_BLOCK",json.dumps(report,sort_keys=True),flush=True)
    if rankmod==k:return report,A,np.empty((k,0))
    _,_,v=np.linalg.svd(A,full_matrices=len(a)<k)
    return report,A,v[rank:].T
def clinical_corners(t,mask,base,basis):
    e=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1),axis=0)
    ends=[]
    for label in ("upper_lip","lower_lip"):
        lp=mask(label);ms=mask("mouth_sock")
        E=e[lp[e].any(1)&ms[e].any(1)]
        ids=np.unique(E[lp[E]])
        assert len(ids)==29
        ends.extend((int(ids[np.argmin(base[ids,0])]),int(ids[np.argmax(base[ids,0])])))
    ends=np.array(ends,dtype=np.int64);assert ends.tolist()==[30567,23995,30608,24043]
    # Unit signs only: outward, up, backward in exact GNM +Y up,+Z front.
    # This does NOT adopt a measured maximum or design amplitude.
    signs=np.c_[np.sign(base[ends,0]),np.ones(4),-np.ones(4)]
    C=(basis[:,ends,:].transpose(1,2,0).astype(np.float64)*signs[:,:,None]*1000.).reshape(12,-1)
    return C,ends
def main():
    t0=time.perf_counter();p=argparse.ArgumentParser()
    for k in ("weights","asset-dir","render-base"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();selftest()
    assert shafile(a.weights)==WEIGHTS and shafile(a.asset_dir/"body.bin")==BODY
    with np.load(a.render_base,allow_pickle=False) as z:base=np.ascontiguousarray(z["base"],dtype="<f4")
    assert base.shape==(37105,3) and digest(base)==BASE
    with np.load(a.weights,allow_pickle=False) as z:
        names=z["expression_names"].tolist();group_names=z["vertex_group_names"].tolist();G=z["vertex_groups"]
        tri=z["triangles"].astype(np.int64).reshape(-1,3);allbasis=z["expression_basis"]
        expected=[f"lower_face_region_{i:03d}" for i in range(150)]
        ix=[i for i,k in enumerate(names) if k.startswith("lower_face_region_")]
        assert [names[i] for i in ix]==expected and allbasis.dtype==np.float32
        basis=np.ascontiguousarray(allbasis[ix]);del allbasis
    assert basis.shape==(150,37105,3) and np.isfinite(basis).all()
    def mask(k):
        m=G[group_names.index(k)];assert np.isin(m,[0,1]).all();return m>0
    hard_upper=mask("upper_teeth_and_gums")&mask("teeth");hard_lower=mask("lower_teeth_and_gums")&mask("teeth")
    eye=mask("eyes")|mask("eye_sockets")
    orbit=mask("left_orbital_region")|mask("right_orbital_region")
    forehead=mask("forehead_region")
    critical=eye|orbit|forehead|hard_upper|hard_lower
    # Generous oral/perioral soft region: allows measured companion nose
    # and cheek tissue, internal mouth/gum/tongue. Explicitly exclude hard
    # teeth, eye/orbit/forehead, ears and non-head. This is a scope audit,
    # not a new anatomically identified displacement mask.
    allowed=np.logical_or.reduce([mask(k) for k in ("upper_lip_region","lower_lip_region","upper_lip","lower_lip","mouth_sock",
        "tongue","gums","left_cheek_region","right_cheek_region","left_zygomatic_region","right_zygomatic_region",
        "left_infraorbital_region","right_infraorbital_region","left_parotid_region","right_parotid_region","chin_region","nose_region")])
    allowed&=mask("head")&~critical&~mask("ears")
    full=~allowed
    C,ends=clinical_corners(tri,mask,base,basis)
    print("NULLSPACE_SOURCE",json.dumps(dict(official_lower_face_modes=len(basis),shape=list(basis.shape),numpy=np.__version__,
        scipy=scipy.__version__,oral_scope_allowed_vertices=int(allowed.sum()),
        hard_upper=int(hard_upper.sum()),hard_lower=int(hard_lower.sum()),eye_socket=int(eye.sum()),
        source_corner_proxy_ids=ends.tolist(),corner_direction_matrix_rank=int(np.linalg.matrix_rank(C))),sort_keys=True),flush=True)
    blocks=(("hard_upper",hard_upper),("hard_lower",hard_lower),("both_hard_teeth",hard_upper|hard_lower),
            ("eye_and_sockets",eye),("orbital_forehead",orbit|forehead),("critical_union",critical),("all_nontarget",full))
    results={};crit=None;fullA=None;null=None
    for k,m in blocks:
        report,A,N=inspect(k,basis,m);results[k]=report
        if k=="critical_union":crit=(report,A,N)
        if k=="all_nontarget":fullA=(report,A,N)
    assert crit is not None and fullA is not None
    Cn=C@fullA[2]
    # Unconstrained sign-direction proxy: solve Cc = ones in arbitrary
    # unit-mm normalization ONLY to demonstrate whether desired direction
    # is algebraically expressive absent fixed non-target constraints.
    # Never save coefficients or apply any resulting source displacement.
    x=np.linalg.lstsq(C,np.ones(12),rcond=None)[0];corner=C@x
    info=dict(unconstrained_direction_residual_max=float(np.max(np.abs(corner-1))),
        unconstrained_all_out_up_back_positive=bool(np.all(corner>0)),all_nontarget_null_columns=int(Cn.shape[1]),
        critical_exact_full_rank=crit[0]["full_exact_rank_certified"],all_nontarget_exact_full_rank=fullA[0]["full_exact_rank_certified"],
        critical_approximate_null_columns=crit[0]["numeric_nullity"],all_nontarget_approximate_null_columns=fullA[0]["numeric_nullity"])
    # Quantitative lower bound for protected motion for ANY c with all 12
    # signed C directions >= gamma (mm): ||A c||_2 >= smin(A)*sqrt(12)*gamma/||C||_2.
    # This is a linear source-space norm bound, not a local anatomical
    # motion threshold or a proposal. For gamma=1 mm arbitrary probe.
    for k,pack in (("critical",crit),("all_nontarget",fullA)):
        r,A,N=pack
        v=A@x
        if len(v):
            info[k+"_unit_direction_least_squares_protected_l2_mm"]=float(np.linalg.norm(v)*1000)
            if r["full_exact_rank_certified"]:
                smin=r["sv_min_mm"]
                info[k+"_protected_l2_lower_bound_per_min_corner_direction_mm"]=float(smin*np.sqrt(12)/np.linalg.norm(C,2))
    if crit[0]["full_exact_rank_certified"] or fullA[0]["full_exact_rank_certified"]:
        # A smaller required block suffices to exclude every nonzero
        # vector in the entire existing 150-dimensional basis family.
        info.update(exact_nonzero_source_nullspace_exists=False,protected_direction_feasibility=False,
            no_candidate_no_geometry_or_render=True,decision="HOLD: full exact finite-field rank certificate on required source constraints")
        print("NULLSPACE_NECESSARY_RESULT",json.dumps(dict(**info,elapsed_s=time.perf_counter()-t0),sort_keys=True),flush=True)
        return
    # No exact full-rank certificate: inspect numerical inequality
    # dimensions, but do not interpret a tolerance nullspace as exact.
    # Separate exact dyadic kernel construction would be a prerequisite.
    print("NULLSPACE_NECESSARY_RESULT",json.dumps(dict(**info,exact_nonzero_source_nullspace_exists=None,
        projected_direction_matrix_rank=int(np.linalg.matrix_rank(Cn)) if Cn.size else 0,
        protected_direction_feasibility=None,no_candidate_no_geometry_or_render=True,
        decision="HOLD: nontrivial exact nullspace not certified; no approximate null masquerading as exact",
        elapsed_s=time.perf_counter()-t0),sort_keys=True),flush=True)
if __name__=="__main__":main()
