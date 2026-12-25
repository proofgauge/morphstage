"""Independent bounded NumPy coupon; not production cloth or material calibration.

A flat pre-tensioned membrane with linear transverse motion, same continuous
area mass, loading, fixed boundary and tangent stiffness on coarse, conforming
locally refined and uniformly refined meshes. No contact, bend, drag, wrinkling,
finite-strain cloth or adaptive time remeshing. Ours SI parameters are synthetic.
"""
from collections import Counter
import argparse,base64,hashlib,json,math,platform,time
import os as _os
from io import BytesIO
import numpy as np

LX,LY=.3,.2
RHO=.2 # kg / square metre (ours)
TENSION=12. # N/m prescribed isotropic membrane tension (ours)
YOUNG2D=400. # N/m, independent plane-stress patch test only (ours)
NU=.25
GRAV=9.81
PRESS=6. # N/m² additional central distributed load (ours)
LO=np.array([.1,.075]);HI=np.array([.2,.125])
REFINE_LO=np.array([.075,.05]);REFINE_HI=np.array([.225,.15])
TF=.12
FRAMES=6
TOL=1e-12

def make(nx,ny):
    P=np.array([(LX*i/nx,LY*j/ny) for j in range(ny+1) for i in range(nx+1)])
    F=[]
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i;b=a+1;c=a+nx+1;d=c+1
            if (i+j)%2:F.extend([(a,b,c),(b,d,c)])
            else:F.extend([(a,b,d),(a,d,c)])
    return P,np.asarray(F,int)

def key(a,b):return tuple(sorted((int(a),int(b))))

def local(P,F):
    # Predetermined physical rectangle enclosing the pressure support.
    # Add edge midpoints of selected faces once. Neighbors with 1/2 marked
    # edges are split conformingly, without changing perimeter or triangles'
    # total material area. No moving/adaptively transferred particle state.
    cent=P[F].mean(1);selected=((cent>REFINE_LO-TOL)&(cent<REFINE_HI+TOL)).all(1)
    split=sorted({key(a,b) for f in F[selected] for a,b in zip(f,np.roll(f,-1))})
    X=list(P);mid={}
    for a,b in split:mid[a,b]=len(X);X.append((P[a]+P[b])/2)
    U=[];counts=Counter()
    for f in F:
        m=[mid.get(key(a,b)) for a,b in zip(f,np.roll(f,-1))];n=sum(x is not None for x in m);counts[n]+=1
        if n==0:U.append(tuple(f))
        elif n==1:
            k=next(i for i,x in enumerate(m) if x is not None);a,b,c=np.roll(f,-k);d=m[k]
            U.extend([(a,d,c),(d,b,c)])
        elif n==2:
            k=next(i for i in range(3) if m[i] is not None and m[(i+1)%3] is not None);a,b,c=np.roll(f,-k);d,e=m[k],m[(k+1)%3]
            U.extend([(a,d,c),(d,b,e),(d,e,c)])
        else:
            a,b,c=f;d,e,g=m;U.extend([(a,d,g),(d,b,e),(g,e,c),(d,e,g)])
    return np.array(X),np.array(U,int),dict(marked_base_faces=int(selected.sum()),original_split_face_counts={str(k):int(v) for k,v in sorted(counts.items())})

def boundary(P):
    return ((abs(P[:,0])<=TOL)|(abs(P[:,0]-LX)<=TOL)|(abs(P[:,1])<=TOL)|(abs(P[:,1]-LY)<=TOL))

def geometry(P,F):
    assert np.isfinite(P).all() and np.isfinite(F).all() and len(np.unique(P,axis=0))==len(P)
    A=P[F];e=A[:,1]-A[:,0];d=A[:,2]-A[:,0];twice=e[:,0]*d[:,1]-e[:,1]*d[:,0]
    assert np.all(twice>0)
    ar=twice/2
    assert abs(ar.sum()-LX*LY)<TOL
    E=Counter(key(a,b) for f in F for a,b in zip(f,np.roll(f,-1)))
    assert max(E.values())<=2 and len(P)-len(E)+len(F)==1
    S=sorted(e for e,n in E.items() if n==1)
    for a,b in S:
        assert any(abs(P[a,k]-v)<=TOL and abs(P[b,k]-v)<=TOL for k,v in ((0,0),(0,LX),(1,0),(1,LY))),"internal nonconforming edge"
    assert abs(sum(np.linalg.norm(P[b]-P[a]) for a,b in S)-2*(LX+LY))<TOL
    G=np.stack((A[:,1]-A[:,2],A[:,2]-A[:,0],A[:,0]-A[:,1]),axis=1)
    # grad N_i=(y_j-y_k,x_k-x_j)/(2A)
    G=np.stack((G[:,:,1],-G[:,:,0]),axis=2)/twice[:,None,None]
    assert np.max(abs(G.sum(1)))<1e-10
    cos=[]
    for k in range(3):
        u=A[:,(k+1)%3]-A[:,k];v=A[:,(k+2)%3]-A[:,k]
        cos.extend((np.sum(u*v,axis=1)/np.linalg.norm(u,axis=1)/np.linalg.norm(v,axis=1)).tolist())
    return ar,G,dict(area_m2=float(ar.sum()),boundary_edges=len(S),edges=len(E),min_angle_deg=float(np.rad2deg(np.arccos(np.clip(max(cos),-1,1)))),
            min_triangle_area_m2=float(ar.min()),max_triangle_area_m2=float(ar.max()),nonmanifold_edges=0,no_internal_boundary=True)

def assemble(P,F):
    ar,G,geom=geometry(P,F);n=len(P);fix=boundary(P);free=~fix
    m=np.bincount(F.ravel(),weights=np.repeat(RHO*ar/3,3),minlength=n)
    assert np.all(m>0) and abs(m.sum()-RHO*LX*LY)<TOL
    cent=P[F].mean(1);loaded=((cent>=LO)&(cent<=HI)).all(1)
    assert abs(ar[loaded].sum()-np.prod(HI-LO))<TOL
    assert ((P[F[loaded]]>=LO-TOL)&(P[F[loaded]]<=HI+TOL)).all()
    # All pressure boundaries align with base cell edges; test even
    # unloaded faces do not have interior overlapping patch bounds.
    lo=P[F].min(1);hi=P[F].max(1)
    overlap=((hi>LO+TOL)&(lo<HI-TOL)).all(1)
    assert np.array_equal(overlap,loaded)
    force=np.bincount(F.ravel(),weights=np.repeat((RHO*GRAV+PRESS*loaded)*ar/3,3),minlength=n)
    total=(RHO*GRAV*LX*LY+PRESS*np.prod(HI-LO))
    assert abs(force.sum()-total)<TOL
    k=TENSION*ar[:,None,None]*np.einsum("tij,tkj->tik",G,G)
    # Compressed COO; no scipy / external solver. Sum exact duplicate terms.
    ii=np.broadcast_to(F[:,:,None],k.shape).ravel()
    jj=np.broadcast_to(F[:,None,:],k.shape).ravel()
    kk,inv=np.unique(ii*n+jj,return_inverse=True)
    val=np.bincount(inv,weights=k.ravel());i=kk//n;j=kk%n
    assert np.allclose(val,val[np.searchsorted(kk,j*n+i)],rtol=0,atol=1e-10)
    diag=val[i==j];assert len(diag)==n and np.all(diag>0)
    rowabs=np.bincount(i,weights=abs(val),minlength=n)
    lam=float((rowabs[free]/m[free]).max());dt=2/np.sqrt(lam)
    mv=lambda x:np.bincount(i,weights=val*x[j],minlength=n)
    # Constant field, affine tension patch, independent plane-stress
    # affine material energy. This confirms area-scaled assembled metric.
    linear=.017*P[:,0]-.011*P[:,1]+.009
    expected=.5*TENSION*LX*LY*(.017**2+.011**2)
    e=.5*float(linear@mv(linear));res=float(np.max(abs(mv(linear)[free])))
    assert abs(e-expected)<1e-12 and res<1e-12
    assert np.max(abs(mv(np.ones(n))))<1e-12
    # Lamé plane-stress 2D coefficients, linear constant strain; this
    # is a separate material patch test, not part of transverse dynamics.
    B=np.array([[.013,.005],[-.003,-.006]]) # prescribed displacement gradient
    dp=P@B.T;gradient=np.einsum("tik,tij->tkj",dp[F],G)
    strain=(gradient+gradient.transpose(0,2,1))/2
    exact=(B+B.T)/2
    lam2=YOUNG2D*NU/(1-NU**2);mu=YOUNG2D/(2*(1+NU))
    material=lambda s: .5*lam2*np.trace(s,axis1=-2,axis2=-1)**2+mu*np.sum(s*s,axis=(-2,-1))
    plane=float(ar@material(strain));plane_exact=float(LX*LY*material(exact))
    assert np.max(abs(strain-exact))<1e-12 and abs(plane-plane_exact)<1e-12
    # Deliberately wrong controls: old common rules (node-count mass and
    # equal edge-extension springs) change their discrete material energy.
    # Never used for main sag. Fixed mass per vertex chosen from base n;
    # identical k per edge chosen synthetic. Counts and edge geometry matter.
    E=np.array(sorted({key(a,b) for f in F for a,b in zip(f,np.roll(f,-1))}))
    r=P[E[:,1]]-P[E[:,0]];d=(P+dp)[E[:,1]]-(P+dp)[E[:,0]]
    badE=.5*YOUNG2D*float(np.sum((np.linalg.norm(d,axis=1)-np.linalg.norm(r,axis=1))**2))
    audit=dict(**geom,vertices=n,triangles=len(F),free_vertices=int(free.sum()),fixed_vertices=int(fix.sum()),all_mass_kg=float(m.sum()),
      free_lumped_mass_kg=float(m[free].sum()),lumped_mass_min_kg=float(m.min()),lumped_mass_max_kg=float(m.max()),
      pressure_area_m2=float(ar[loaded].sum()),total_load_N=float(force.sum()),free_load_N=float(force[free].sum()),
      affine_membrane_energy_J=e,affine_membrane_exact_J=expected,affine_membrane_free_residual_N=res,
      affine_plane_stress_energy_J=plane,affine_plane_stress_exact_J=plane_exact,
      max_plane_strain_error=float(np.max(abs(strain-exact))),
      control_equal_node_mass_kg=float(n*RHO*LX*LY/((12+1)*(8+1))),
      control_equal_edge_spring_energy_J=badE,stiffness_entries=len(val),gershgorin_omega2_bound=lam,explicit_verlet_stable_dt_bound_s=float(dt),
      core_array_bytes=int(sum(a.nbytes for a in (P,F,ar,G,m,force,free,fix,i,j,val,diag))))
    return dict(P=P,F=F,ar=ar,G=G,m=m,force=force,free=free,fix=fix,mv=mv,diag=diag,dt=dt,audit=audit)

def pcg(z):
    f=z["force"]*z["free"];x=np.zeros_like(f);r=f.copy();pre=r/z["diag"];p=pre.copy();r0=float(np.linalg.norm(f));q=float(r@pre)
    assert r0>0
    for it in range(1,2001):
        kp=z["mv"](p)*z["free"];den=float(p@kp);assert den>0
        alpha=q/den;x+=alpha*p;r-=alpha*kp
        if np.linalg.norm(r)<=1e-11*r0:break
        pre=r/z["diag"];q1=float(r@pre);p=pre+(q1/q)*p;q=q1
    actual=float(np.linalg.norm((z["mv"](x)-f)*z["free"])/r0)
    assert it<2000 and actual<=2e-11 and not x[z["fix"]].any()
    return x,dict(pcg_iterations=it,relative_static_residual=actual)

def simulate(z,steps):
    f=z["force"]*z["free"];m=z["m"];mv=z["mv"];fix=z["fix"];dt=TF/steps
    assert dt<=z["dt"]*.8+1e-15 and steps%FRAMES==0
    def accel(w):a=(f-mv(w))/m;a[fix]=0.;return a
    w=np.zeros_like(f);v=w.copy();a=accel(w);snap=[w.copy()]
    emax=0.;workmax=0.
    # Undamped constant-load step response, velocity Verlet with same
    # boundaries; all stages sample the same physical instants.
    for t in range(1,steps+1):
        v+=.5*dt*a;w+=dt*v;a=accel(w);v+=.5*dt*a
        if t%(steps//FRAMES)==0:
            snap.append(w.copy())
        u=.5*float(w@mv(w));ke=.5*float(m@(v*v));work=float(f@w)
        emax=max(emax,abs(ke+u-work));workmax=max(workmax,abs(ke)+abs(u)+abs(work))
    assert not w[fix].any() and not v[fix].any()
    return np.array(snap),dict(steps=steps,dt_s=dt,relative_energy_balance_error=float(emax/max(workmax,1e-30)),peak_absolute_energy_balance_J=emax)

def samples(z,xy):
    A=z["P"][z["F"]];lo=A.min(1);hi=A.max(1);G=z["G"];I=[];W=[]
    for p in xy:
        rows=np.flatnonzero(((lo<=p+TOL)&(hi>=p-TOL)).all(1));assert len(rows)
        w=np.einsum("tij,tj->ti",G[rows],p-A[rows,0])+np.array([1.,0.,0.])
        hit=np.flatnonzero((w>=-TOL).all(1)&(w<=1+TOL).all(1));assert len(hit)
        k=hit[0];I.append(z["F"][rows[k]]);W.append(w[k])
    I=np.array(I,int);W=np.array(W);assert np.max(abs(W.sum(1)-1))<TOL
    assert np.max(abs(np.einsum("ni,nij->nj",W,z["P"][I])-xy))<TOL
    return I,W

def value(x,I,W):return np.einsum("...ni,ni->...n",x[...,I],W)

def error(x,y):
    a=x-y
    return dict(rms_mm=float(np.sqrt(np.mean(a*a))*1000),max_mm=float(np.max(abs(a))*1000),
                relative_rms=float(np.linalg.norm(a)/max(np.linalg.norm(y),1e-30)))

def steps_for(dt):return FRAMES*math.ceil(TF/(.75*dt*FRAMES))

def paired_benchmark(data,common):
    """Interleave local/uniform to expose rather than hide timing noise."""
    result={}
    for tag,nstep in (("common",common),("own",steps_for(data["local"]["dt"]))):
        if tag=="own":assert nstep==steps_for(data["uniform"]["dt"])
        for k in ("local","uniform"):simulate(data[k],nstep) # warm
        rows=[]
        for i in range(7):
            row={}
            for k in (("local","uniform") if i%2==0 else ("uniform","local")):
                t=time.process_time()
                for _ in range(8):simulate(data[k],nstep)
                row[k]=(time.process_time()-t)/8
            rows.append(row)
        result[tag]=dict(steps=nstep,repetitions_per_block=8,paired_blocks=rows,
          local_median_cpu_s=float(np.median([r["local"] for r in rows])),uniform_median_cpu_s=float(np.median([r["uniform"] for r in rows])),
          uniform_over_local_ratios=[r["uniform"]/r["local"] for r in rows],median_paired_ratio=float(np.median([r["uniform"]/r["local"] for r in rows])))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--draw",action="store_true");a=p.parse_args();start=time.process_time()
    coarse=make(12,8);lp,lf,refine=local(*coarse)
    shapes={"coarse":coarse,"local":(lp,lf),"uniform":make(24,16),"reference":make(48,32)}
    data={}
    for name,(P,F) in shapes.items():
        t=time.process_time();z=assemble(P,F);cost=time.process_time()-t;z["audit"]["assembly_cpu_s"]=cost;data[name]=z
    common=steps_for(min(z["dt"] for z in data.values()))
    xy=np.array([(LX*i/30,LY*j/20) for j in range(21) for i in range(31)])
    assert np.array_equal(xy[10*31+15],[LX/2,LY/2])
    out={};static={};dyn={};own={}
    for name,z in data.items():
        t=time.process_time();u,info=pcg(z);cost=time.process_time()-t
        I,W=samples(z,xy);static[name]=value(u,I,W)
        frames=[];rt=[];ot=[];ds=None;os=None
        nown=steps_for(z["dt"])
        # 5 repeated integrations, one common time step, one mesh's own
        # conservative stability step. Include energy audit CPU overhead.
        for _ in range(5):
            t=time.process_time();s,di=simulate(z,common);rt.append(time.process_time()-t)
            t=time.process_time();b,binfo=simulate(z,nown);ot.append(time.process_time()-t)
            if ds is None:ds=s;os=b
            else:assert np.array_equal(ds,s) and np.array_equal(os,b)
        dyn[name]=value(ds,I,W);own[name]=value(os,I,W)
        gradient=lambda x:np.einsum("...ti,tij->...tj",x[...,z["F"]],z["G"])
        slope=float(max(np.max(np.linalg.norm(gradient(u),axis=-1)),np.max(np.linalg.norm(gradient(ds),axis=-1)),np.max(np.linalg.norm(gradient(os),axis=-1))))
        q=dict(**z["audit"],**info,static_cpu_s=cost,static_center_sag_mm=float(static[name][10*31+15]*1000),
            static_max_sample_sag_mm=float(static[name].max()*1000),max_observed_sample_slope=slope,
            common_dynamic={**di,"cpu_s_all":rt,"median_cpu_s":float(np.median(rt)),"center_sag_mm":(dyn[name][:,10*31+15]*1000).tolist()},
            own_dynamic={**binfo,"cpu_s_all":ot,"median_cpu_s":float(np.median(ot)),"center_sag_mm":(own[name][:,10*31+15]*1000).tolist()})
        out[name]=q
    for k,v in out.items():
        v["static_vs_reference"]=error(static[k],static["reference"])
        v["common_dynamic_vs_reference"]=error(dyn[k][1:],dyn["reference"][1:])
        v["own_dynamic_vs_reference"]=error(own[k][1:],dyn["reference"][1:])
        v["own_vs_common_timestep"]=error(own[k][1:],dyn[k][1:])
        assert v["max_observed_sample_slope"]<.1
        assert v["common_dynamic"]["relative_energy_balance_error"]<.03 and v["own_dynamic"]["relative_energy_balance_error"]<.03
    # No quality claim solely from count. Reference is finite, not exact.
    paired=paired_benchmark(data,common)
    result=dict(phase="result",decision="LIMITED_LINEAR_COUPON_ONLY_HOLD_GARMENT",
        params_ours=dict(LX_m=LX,LY_m=LY,rho_kg_m2=RHO,tension_N_m=TENSION,young2d_N_m=YOUNG2D,nu=NU,pressure_N_m2=PRESS,gravity_m_s2=GRAV,load_lo=LO.tolist(),load_hi=HI.tolist(),
            refine_lo=REFINE_LO.tolist(),refine_hi=REFINE_HI.tolist(),duration_s=TF,sample_times_s=np.linspace(0,TF,FRAMES+1).tolist()),
        runtime=dict(python=platform.python_version(),numpy=np.__version__,platform=platform.machine(),openblas_threads=_os.getenv('OPENBLAS_NUM_THREADS'),omp_threads=_os.getenv('OMP_NUM_THREADS')),sample_grid=[31,21],local_refine=refine,mesh_results=out,paired_cpu_benchmark=paired,common_steps=common,whole_measurement_cpu_s=float(time.process_time()-start))
    print(json.dumps(result,allow_nan=False),flush=True)
    if a.draw:
        from PIL import Image,ImageDraw
        im=Image.new("RGB",(1200,650),(23,29,38));d=ImageDraw.Draw(im);d.text((12,10),"FIXED BOUNDARY PRE-TENSION COUPON | Ours small-deflection model | NOT real cloth",fill="white")
        d.text((12,29),"Same area and loads; mesh & static sag on common scale; dynamic center histories below.",fill="white")
        colors=[(141,195,255),(97,224,159),(255,190,91),(230,229,234)]
        names=list(data);span=max(q.max() for q in static.values());s=1100
        for idx,k in enumerate(names):
            z=data[k];P=z["P"];F=z["F"];X=P*np.array([900,900])+np.array([idx*300+15,55])
            # Uniform physical in-plane scale (same in every panel).
            U,_=pcg(z)
            for face in F:
                m=float(U[face].mean()/span);c=(int(25+90*m),int(48+133*m),int(84+130*m))
                d.polygon([tuple(v) for v in X[face]],fill=c,outline=(53,65,80))
            d.text((idx*300+15,245),f"{k}: {len(F)} tris, {len(P)} vertices",fill=colors[idx])
            d.text((idx*300+15,267),f"static rms delta {out[k]['static_vs_reference']['rms_mm']:.4f} mm",fill="white")
            d.text((idx*300+15,285),f"mass {z['m'].sum()*1000:.3f} g",fill="white")
        x0,y0,x1,y1=70,588,1148,335
        allc=max(max(v["common_dynamic"]["center_sag_mm"]) for v in out.values())
        d.line((x0,y0,x1,y0),fill="white");d.line((x0,y0,x0,y1),fill="white")
        for i in range(7):
            x=x0+(x1-x0)*i/6;d.line((x,y0,x,y0+5),fill="white");d.text((x-10,y0+9),f"{i*20}",fill="white")
        for idx,k in enumerate(names):
            y=out[k]["common_dynamic"]["center_sag_mm"];A=[(x0+(x1-x0)*i/6,y0-(y0-y1)*v/allc) for i,v in enumerate(y)]
            d.line(A,fill=colors[idx],width=3)
            for x,q in A:d.ellipse((x-2,q-2,x+2,q+2),fill=colors[idx])
            d.text((930,313+16*idx),k,fill=colors[idx])
        d.text((65,312),f"center normal deflection 0…{allc:.3f} mm",fill="white");d.text((577,620),"time (ms); display samples 20ms, integration internal steps much smaller",fill="white")
        buf=BytesIO();im.save(buf,format="JPEG",quality=86,optimize=True);jpg=buf.getvalue()
        print(json.dumps(dict(phase="visual",width=im.width,height=im.height,sha256=hashlib.sha256(jpg).hexdigest(),jpeg_base64=base64.b64encode(jpg).decode())),flush=True)
if __name__=="__main__":main()
